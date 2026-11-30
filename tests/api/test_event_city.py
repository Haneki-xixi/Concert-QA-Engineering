#POST + json=：通常用于发送 JSON 请求体。
# #GET + params=：用于传递 URL 查询参数。
import pytest
import requests


@pytest.mark.parametrize(
    "city,expected_count",
    [
        ("Antananarivo",8),
        ("guangzhou",0),
        ("antananarivo",8),
        ("ANTANANARIVO",8)
    ]
)

def test_event_city(city,expected_count):
    url="http://localhost:8000/api/v1/events/"
    response = requests.get(url, params={"city": city}, timeout=10)

#服务器 200说明请求成功，不保证返回的演出真的位于广州。
    assert response.status_code==200 #请求是否成功
    data = response.json()
    events = data["results"]
    #接口声明的数量是否正确
    assert data["count"]==expected_count,(f"接口数量：{data["count"]}，预期数量：{expected_count}")

    #实际返回的数量是否正确
    assert len(events)==expected_count,(f"实际返回数量：{len(events)},预期数量：{expected_count}")

    #每场演出的城市是否正确
    for event in events:
        assert event["city"].lower() == city.lower(),(f"实际城市：{event["city"]},请求城市：{city}")
    

