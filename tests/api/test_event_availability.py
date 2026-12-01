import requests
import pytest
import uuid
event_ids = [
    "fddb7d9a-6bbc-44e4-b2fa-9bfa9b63c187",
    "3c3632cb-cd05-4fe4-aae6-3aa802df1b95",
    "4b0d46c8-ef4f-4f12-94ba-7c1f2b6f73d6"
]

@pytest.mark.parametrize(
        "event_id",event_ids
)
#验证演出库存查询接口返回的数据是否符合库存业务规则
def test_event_availability_inventory(event_id):

    url =  f"http://localhost:8000/api/v1/events/{event_id}/availability/"

    response = requests.get(url,timeout=10)
    assert response.status_code == 200

    data = response.json()

    assert event_id == data["event_id"]
    assert data["ticket_types"],"ticket_types列表不能为空"
    ticket_types = data["ticket_types"]
    for ticket_type in ticket_types:
        capacity = ticket_type["capacity"]
        held = ticket_type["held"]
        sold = ticket_type["sold"]
        available = ticket_type["available"]
        assert capacity >=0
        assert held >= 0
        assert sold >=0
        assert available >= 0
        assert held + sold <= capacity
        assert available == capacity - held - sold



@pytest.mark.parametrize(
        "event_id",event_ids
)
#验证指定演出的所有票种库存是否与数据库中的实际记录一致。
def test_event_availability_db_consistency(event_id,db_conn):

    url= f"http://localhost:8000/api/v1/events/{event_id}/availability/"

    response=requests.get(url,timeout=10)
    assert response.status_code == 200

    data = response.json()
    ticket_types= data["ticket_types"]
    assert ticket_types

    api_inventory={}
    for ticket_type in ticket_types:
        ticket_type_id = ticket_type["ticket_type_id"]
        assert ticket_type_id not in api_inventory, (f"接口重复返回票种：{ticket_type_id}")
        api_inventory[ticket_type_id]={
            "capacity":ticket_type["capacity"],
            "held":ticket_type["held"],
            "sold":ticket_type["sold"],
            "available":ticket_type["available"]
        }

    with db_conn.cursor() as cur:
        cur.execute(
            """
            select
            ticket_type_id,capacity,held_count,sold_count,
            capacity-held_count-sold_count as available
            from inventory_inventorybucket
            where event_id = %s;
            """,(event_id,)
        )
        db_rows = cur.fetchall()
        assert db_rows ,'查询结果应该不为空'
        db_inventory={}
        for row in db_rows:
            ticket_type_id = str(row[0])
            capacity = row[1]
            held_count = row[2]
            sold_count = row[3]
            available =  row[4]

            db_inventory[ticket_type_id]={
                "capacity":capacity,
                "held":held_count,
                "sold":sold_count,
                "available":available
            }

    assert api_inventory.keys() == db_inventory.keys(), (
        "API与数据库的票种ID不一致"
    )

    for ticket_type_id in api_inventory:
        api_stock = api_inventory[ticket_type_id]
        db_stock = db_inventory[ticket_type_id]

        for field in ["capacity", "held", "sold", "available"]:
            assert api_stock[field] == db_stock[field], (
                f"票种 {ticket_type_id} 的 {field} 不一致："
                f"API={api_stock[field]}，DB={db_stock[field]}"
            )



# 验证不存在的演出库存查询能否返回规范的错误响应
def test_event_availability_not_found():
    event_id = str(uuid.uuid4())
    url = f"http://localhost:8000/api/v1/events/{event_id}/availability/"

    response = requests.get(url, timeout=10)
    assert response.status_code == 404

    data = response.json()

    assert data["code"] == "not_found"
    assert data["message"] == "Not found."
    assert data["details"]["detail"] == "No Event matches the given query."
    assert data["request_id"], "request_id 不能为空"



# 验证匿名用户无法查询草稿演出的库存
def test_anonymous_cannot_view_draft_availability(draft_event):
    event_id = draft_event["id"]
    url = f"http://localhost:8000/api/v1/events/{event_id}/availability/"

    response = requests.get(url, timeout=10)
    assert response.status_code == 404

    data = response.json()

    assert data["code"] == "not_found"
    assert data["message"] == "Not found."
    assert data["details"]["detail"] == "No Event matches the given query."
    assert data["request_id"]



#验证owner能够正常查询自己尚未发布的演出库存，并且尚未配置票种的演出能够正确返回空库存
def test_owner_can_view_draft_availability(draft_event, owner_headers):
    event_id = draft_event["id"]
    url = f"http://localhost:8000/api/v1/events/{event_id}/availability/"

    response = requests.get(url, headers=owner_headers, timeout=10)
    assert response.status_code == 200

    data = response.json()

    assert data["event_id"] == event_id
    assert data["version"] == draft_event["version"]
    assert data["ticket_types"] == []
    assert data["seats"] == []