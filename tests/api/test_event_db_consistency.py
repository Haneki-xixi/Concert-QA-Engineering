
import requests

#请求 API → 提取 ID → 查询数据库 → 比较结果。
def test_event_api_db_consistency(db_conn):
    url="http://localhost:8000/api/v1/events/"

    response = requests.get(url,timeout=10)

    #确保 API 请求成功。
    assert response.status_code == 200

    data = response.json()

    assert data["results"],"演出列表为空"
    #从演出列表中拿到第一场演出
    event = data["results"][0]

    #从字典中提取字段保存为变量，后面用于数据库查询和一致性断言。
    event_id = event["id"]
    event_title = event["title"]
    event_status = event["status"]

    with db_conn.cursor() as cur:
        cur.execute("""
                    SELECT id, title, status
                    FROM events_event
                    WHERE id = %s;
                    """,(event_id,))
    #event_id：从 API 动态获取的演出 ID 
    # #(event_id,)：只有一个元素的 Python 元组，末尾的逗号不能省略
    #fetchone() 从 SQL 查询结果中取出一行数据。
        db_event = cur.fetchone()

    assert db_event is not None, "数据库中找不到对应演出"
    assert event_title == db_event[1], (f"演出标题不一致：API={event_title}, DB={db_event[1]}")
    assert event_status == db_event[2], (f"演出状态不一致：API={event_status}, DB={db_event[2]}")
    assert event_id == str(db_event[0]), (f"演出id不一致：API = {event_id}, DB={str(db_event[0])}")


