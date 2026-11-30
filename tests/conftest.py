# 自动化测试框架共享集合
from psycopg import sql
import os
import uuid
import psycopg
import pytest
from dotenv import load_dotenv
import requests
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
                    


        
        
        
        

    
    



                
                
                
        


