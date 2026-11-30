import uuid
import pytest
import requests

#查询真实存在的演出
def test_event_detail_success():
    # 1. 请求演出列表接口
    list_url="http://localhost:8000/api/v1/events/"
    list_response=requests.get(list_url,timeout=10)
    
    # 2. 校验列表接口状态码
    assert list_response.status_code==200
    
    # 3. 提取 event_id 和 expected_title
    list_data=list_response.json()
    assert len(list_data["results"]) > 0, "演出列表为空，无法进行详情测试"
    
    event_id=list_data["results"][0]["id"]
    expected_title=list_data["results"][0]["title"]

    # 4. 动态拼接 detail_url
    detail_url = f"{list_url}{event_id}/"

    # 5. 请求演出详情接口
    detail_response=requests.get(detail_url,timeout=10)

    # 6. 校验详情接口状态码
    assert detail_response.status_code==200
    detail_data=detail_response.json()

    # 7. 校验演出 ID
    assert event_id == detail_data["id"]

    # 8. 校验演出名称
    assert expected_title == detail_data["title"]

#查询不存在的演出
def test_event_detail_not_found():
    list_url="http://localhost:8000/api/v1/events/"

    invalid_event_id = str(uuid.uuid4())

    detail_url = f"{list_url}{invalid_event_id}/"

    response=requests.get(detail_url,timeout=10)
    data=response.json()

    assert response.status_code == 404, f"实际状态码：{response.status_code}"
    print(data)
    assert data["code"]=="not_found"
    assert data["message"]=="Not found."
    assert data["details"]["detail"]=="No Event matches the given query."
    assert data["request_id"], "request_id 不能为空"

#输入格式错误的演出ID
@pytest.mark.parametrize(
        "invalid_event_id",
        ["abc123", "12345", "invalid-uuid"]
)

def test_event_detail_invalid_uuid(invalid_event_id):
    list_url="http://localhost:8000/api/v1/events/"

    detail_url = f"{list_url}{invalid_event_id}/"

    response=requests.get(detail_url,timeout=10)
    data=response.json()

    assert response.status_code==404
    assert data["code"]=="not_found"
    assert data["message"]==  "Not found."
    assert data["details"]["detail"]==  "Not found."
    assert data["request_id"], "request_id 不能为空"






   
