import requests

#测试认证请求头
def test_owner_headers(owner_headers):
    assert "Authorization" in owner_headers, "不存在Authorization键"
    assert owner_headers["Authorization"].startswith("Bearer ")

    token = owner_headers["Authorization"].split(" ")[1]
    assert token.strip(), "Token不能为空"

#测试数据准备
def test_draft_event_fixture(draft_event):
    assert draft_event["id"]
    assert draft_event["status"] == "DRAFT"
    assert draft_event["title"] == "QA Draft Concert"
    assert draft_event["slug"].startswith("qa-draft-")


#通过 yield event_data = draft_event（一个oython字典
#将演出数据传递给测试函数，模拟匿名用户访问草稿演出
def test_anonymous_cannot_view_draft(draft_event):
    # 提取演出 ID
    event_id = draft_event["id"]

    # 构造详情接口 URL
    detail_url = f"http://localhost:8000/api/v1/events/{event_id}/"

    # 发送 GET 请求
    response = requests.get(detail_url,timeout=10)

    # 解析响应
    data = response.json()

    # 执行断言
    assert response.status_code == 404
    assert data["code"] == "not_found"
    assert data["message"] == "Not found."
    assert data["details"]["detail"] == "No Event matches the given query."
    assert data["request_id"], "request_id 不能为空"


#模拟owner用户登录访问草稿演出
#字典draft_event = POST 创建演出的响应=	预期值
#字典data        =	GET 查询演出详情的响应=	实际值
def test_owner_can_view_draft(draft_event, owner_headers):
    # 提取演出 ID
    event_id = draft_event["id"]

    # 构造详情接口 URL
    detail_url = f"http://localhost:8000/api/v1/events/{event_id}/"

    # 携带认证请求头发送 GET 请求
    response = requests.get(detail_url,headers=owner_headers,timeout=10)

    # 断言状态码为 200
    assert response.status_code == 200

    # 解析 JSON
    data = response.json()

    # 执行业务断言
    assert data["id"] == draft_event["id"]
    assert data["title"] == draft_event["title"]
    assert data["status"] == draft_event["status"]
    assert data["slug"] == draft_event["slug"]
    assert data["organization_id"] == draft_event["organization_id"]

#测试断言失败后的自动清理
#def test_draft_cleanup_on_failure(draft_event):
    #print("本次测试演出ID：", draft_event["id"])
    #assert False, "主动模拟测试失败"

