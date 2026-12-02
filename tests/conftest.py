# 自动化测试框架共享集合
from psycopg import sql
import os
import uuid
import psycopg
import pytest
from dotenv import load_dotenv
import requests
from pathlib import Path
from dotenv import dotenv_values
from datetime import datetime, timezone
EVENT_RELATED_TABLES = [
                    "audit_auditlog",
                    "checkins_checkin",
                    "events_eventseat",
                    "events_eventsection",
                    "events_eventtickettype",
                    "inventory_inventorybucket",
                    "inventory_seatclaim",
                    "inventory_seatclaimhistory",
                    "orders_order",
                    "organizations_eventstaffassignment",
                    "promotions_promotion",
                    "reservations_reservation",
                    "tickets_ticket"
                ]

# 给需要它的测试函数提供登录接口 URL
@pytest.fixture(scope ="session")
def login_url():
    """提供登录接口地址。"""
    load_dotenv(".env", override=True)
    base_url = os.getenv("TEST_BASE_URL", "http://localhost:8000")
    return f"{base_url.rstrip('/')}/api/v1/auth/login/"

@pytest.fixture
def test_email():
    """提供测试账号邮箱。"""
    load_dotenv(".env", override=True)
    return os.getenv("TEST_EMAIL")

@pytest.fixture
def test_password():
    "提供测试账号的密码"
    load_dotenv(".env", override= True)
    return os.getenv("TEST_PASSWORD")

@pytest.fixture
def db_conn():
    """为测试函数提供 PostgreSQL 数据库连接。"""
    load_dotenv(".env", override=True)
    #创建数据库连接
    conn = psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
    )

    try:
        yield conn #把连接提供给测试函数
    finally:
        conn.close() #清理代码：抛出异常也会关闭连接


@pytest.fixture(scope = "session")
def owner_headers(login_url):
    load_dotenv(".env",override=True)
    owner_email=os.getenv("OWNER_EMAIL")
    owner_password=os.getenv("OWNER_PASSWORD")

    login_payload={
        "email":owner_email,
        "password":owner_password
    }

    login_response=requests.post(
        login_url,
        json=login_payload,
        timeout=10)
    assert login_response.status_code==200

    access_token=login_response.json()["access"]
    headers={
        "Authorization": f"Bearer {access_token}"
    }
    return headers


@pytest.fixture
def draft_event(owner_headers, db_conn):
    # 自己实现创建演出的部分
    # 生成slug，获取organization_id
    slug = f"qa-draft-{uuid.uuid4().hex}"
    owner_organization_id=os.getenv("OWNER_ORGANIZATION_ID")

    #构造 event_payload
    event_payload = {
    "organization_id": owner_organization_id,
    "slug": slug,
    "title": "QA Draft Concert",
    "start_at": "2027-02-01T19:00:00Z",
    "end_at": "2027-02-01T22:00:00Z",
    "sales_start_at": "2027-01-01T10:00:00Z",
    "sales_end_at": "2027-02-01T18:00:00Z"
}

    created = False
    response_event_id = None

    try:
        #发送post请求创建演出
        event_url="http://localhost:8000/api/v1/events/"
        event_response=requests.post(
            event_url,
            json=event_payload,
            headers=owner_headers,
            timeout=10
        )

        #检查状态码201
        assert event_response.status_code==201

        #更新created
        created = True

        #创建成功但 Setup 异常后的自动清理
        #raise RuntimeError("模拟创建成功后发生异常")

        #解析json,提取响应ID
        event_data = event_response.json()
        response_event_id = event_data["id"]

        #yield测试数据
        yield event_data

    finally:
        try:
            with db_conn.cursor() as cur:
                # 执行参数化 SQL 查询
                cur.execute(
                    """
                    SELECT id,status
                    FROM events_event
                    WHERE organization_id= %s
                    AND slug= %s
                    FOR UPDATE
                    """,(owner_organization_id,slug)
                )

                # 获取 event_row
                event_row=cur.fetchone()

                if event_row is None:
                    #断言not created
                    assert not created, "接口返回201，但数据库中未找到演出"
                    #提交事务
                    db_conn.commit()

                else:
                    #元组解包
                    event_id,event_status=event_row
                    if response_event_id is not None:
                        ## 断言接口 ID 与数据库 ID 一致
                        assert response_event_id == str(event_id), "接口与数据库中的演出ID不一致"

                    #检查DRAFT状态
                    assert event_status == 'DRAFT',f"实际状态：{event_status}"
                    
                    #循环检查13张关联表
                    for table_name in EVENT_RELATED_TABLES:
                        # 构造 SQL
                        query=sql.SQL(
                            "SELECT COUNT(*) FROM {} WHERE event_id = %s"
                        ).format(sql.Identifier(table_name))
                        # 执行查询
                        cur.execute(query,(event_id,))
                        # 提取数量
                        related_count=cur.fetchone()[0]
                        # 断言数量为 0
                        assert related_count == 0, (
                            f"{table_name} 存在 {related_count} 条关联记录，禁止删除演出"
                        )

                    # 执行参数化 DELETE
                    cur.execute(
                    """
                    DELETE FROM events_event
                    WHERE id = %s
                    AND slug = %s
                    AND status = 'DRAFT'
                    """,
                    (event_id,slug)
                    )
                    # 检查 rowcount
                    assert cur.rowcount == 1, "删除数量异常" 
                    # 提交事务
                    db_conn.commit()
                    
        except Exception:
            db_conn.rollback()
            raise


#提供独立测试环境的配置信息,读取 .env.qa 文件。
@pytest.fixture(scope="session")
def qa_config():
    env_path = Path(__file__).resolve().parents[1] / ".env.qa"
    config = dotenv_values(env_path)

    assert config.get("TEST_BASE_URL") == "http://127.0.0.1:8001"
    assert config.get("DB_HOST") == "127.0.0.1"
    assert config.get("DB_PORT") == "5434"
    assert config.get("DB_NAME") == "ticket_test"

    return config

#为写入型测试提供独立 PostgreSQL 数据库连接，用于查询预订前后的库存变化、预订状态和订单状态。
@pytest.fixture
def qa_db_conn(qa_config):
    conn = psycopg.connect(
        host=qa_config["DB_HOST"],
        port=int(qa_config["DB_PORT"]),
        dbname=qa_config["DB_NAME"],
        user=qa_config["DB_USER"],
        password=qa_config["DB_PASSWORD"],
        autocommit=True,
    )

    try:
        yield conn
    finally:
        conn.close()


#提供已经登录的用户身份凭证。调用登录接口获得 Token。
@pytest.fixture(scope="session")
def qa_headers(qa_config):
    login_url = f"{qa_config['TEST_BASE_URL']}/api/v1/auth/login/"

    payload = {
        "email": qa_config["TEST_EMAIL"],
        "password": qa_config["TEST_PASSWORD"],
    }

    response = requests.post(
        login_url,
        json=payload,
        timeout=10,
    )

    assert response.status_code == 200

    return {
        "Authorization": f"Bearer {response.json()['access']}"
    }

#提供当前测试需要使用的演出和普通票种信息。
def get_general_ticket(base_url, slug, require_on_sale=True):
    url = f"{base_url}/api/v1/events/"
    response = requests.get(url, timeout=10)

    assert response.status_code == 200

    events = response.json()["results"]
    now = datetime.now(timezone.utc)

    for event in events:
        if event["slug"] != slug:
            continue

        sales_start = datetime.fromisoformat(
            event["sales_start_at"]
        )
        sales_end = datetime.fromisoformat(
            event["sales_end_at"]
        )
        event_start = datetime.fromisoformat(
            event["start_at"]
        )

        if require_on_sale:
            assert event["status"] == "PUBLISHED"
            assert sales_start <= now < sales_end
            assert now < event_start

        for ticket in event["ticket_types"]:
            if ticket["kind"] == "GENERAL":
                return {
                    "event_id": event["id"],
                    "ticket_type_id": ticket["id"],
                    "title": event["title"],
                    "price_minor": ticket["price_minor"],
                    "currency": ticket["currency"],
                    "per_order_limit": ticket["per_order_limit"],
                    "status": event["status"],
                }

    pytest.fail("未找到符合条件的普通票测试数据")


@pytest.fixture
def qa_general_ticket(qa_config):
    return get_general_ticket(
        qa_config["TEST_BASE_URL"],
        "event-4"
    )


@pytest.fixture
def qa_limited_ticket(qa_config):
    return get_general_ticket(
        qa_config["TEST_BASE_URL"],
        "event-6"
    )


@pytest.fixture
def qa_closed_ticket(qa_config):
    return get_general_ticket(
        qa_config["TEST_BASE_URL"],
        "event-7",
        require_on_sale=False
    )


        
        
        
        

    
    



                
                
                
        


