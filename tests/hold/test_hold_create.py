from utils.inventory import get_inventory
import uuid
import requests
import pytest
from utils.reservation import find_reservation

def test_hold_data_ready(qa_general_ticket, qa_db_conn):
    ticket_type_id = qa_general_ticket["ticket_type_id"]

    inventory = get_inventory(qa_db_conn, ticket_type_id)

    print("\n演出信息:", qa_general_ticket)
    print("当前库存:", inventory)

    assert inventory["available"] >= 2


def test_find_reservation_not_found(qa_config, qa_db_conn):
    result = find_reservation(
        qa_db_conn,
        qa_config["TEST_EMAIL"],
        str(uuid.uuid4())
    )

    assert result is None


#用户成功预订两张普通票
def test_hold_create_success(
    qa_config,
    qa_headers,
    qa_general_ticket,
    qa_db_conn
):
    base_url = qa_config["TEST_BASE_URL"]
    event_id = qa_general_ticket["event_id"]
    ticket_type_id = qa_general_ticket["ticket_type_id"]
    quantity = 2

    # 1. 查询预订前库存
    inventory_before = get_inventory(
        qa_db_conn, ticket_type_id
    )

    assert inventory_before["available"] >= quantity
    assert inventory_before["held"] == 0

    # 2. 构造请求头
    idempotency_key = str(uuid.uuid4())

    headers = {
        **qa_headers,
        "Idempotency-Key": idempotency_key
    }

    # 3. 构造请求体
    payload = {
        "event_id": event_id,
        "items": [
            {
                "ticket_type_id": ticket_type_id,
                "quantity": quantity
            }
        ]
    }

    try:
        # 4. 发送预订请求
        url = f"{base_url}/api/v1/reservations/"

        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=10
        )

        # 5. 校验接口响应
        assert response.status_code == 201, response.text

        data = response.json()

        assert data["event_id"] == event_id
        assert data["status"] == "ACTIVE"
        assert len(data["items"]) == 1

        item = data["items"][0]

        assert item["ticket_type_id"] == ticket_type_id
        assert item["quantity"] == quantity
        assert item["unit_price_minor"] == qa_general_ticket["price_minor"]
        assert item["currency"] == qa_general_ticket["currency"]
        assert item["status"] == "ACTIVE"

        # 6. 查询预订后库存
        inventory_after = get_inventory(
            qa_db_conn, ticket_type_id
        )

        # 7. 校验库存变化
        assert inventory_after["capacity"] == inventory_before["capacity"]
        assert inventory_after["held"] == inventory_before["held"] + quantity
        assert inventory_after["sold"] == inventory_before["sold"]
        assert inventory_after["available"] == inventory_before["available"] - quantity

        print("\n预订前库存:", inventory_before)
        print("预订后库存:", inventory_after)

    finally:
        # 8. 查询本次测试创建的预订
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )

        # 9. 如果预订存在且仍然有效，则取消
        if reservation is not None:
            if reservation["status"] == "ACTIVE":
                reservation_id = reservation["id"]

                cancel_url = (
                    f"{base_url}/api/v1/reservations/"
                    f"{reservation_id}/cancel/"
                )

                cancel_response = requests.post(
                    cancel_url,
                    headers=qa_headers,
                    timeout=10
                )

                assert cancel_response.status_code == 200, cancel_response.text
                assert cancel_response.json()["status"] == "CANCELLED"

        # 10. 验证库存恢复
        inventory_restored = get_inventory(
            qa_db_conn, ticket_type_id
        )

        assert inventory_restored == inventory_before

        print("清理后库存:", inventory_restored)


def test_limited_ticket_ready(

    qa_limited_ticket,
    qa_db_conn
):
    inventory = get_inventory(
        qa_db_conn,
        qa_limited_ticket["ticket_type_id"]
    )

    print("\n票种信息:", qa_limited_ticket)
    print("当前库存:", inventory)

    assert inventory["available"] == 2
    assert inventory["held"] == 0
    assert qa_limited_ticket["per_order_limit"] >= 3



#验证用户请求3张门票、实际库存只有2张时
def test_hold_insufficient_inventory(
    qa_config,
    qa_headers,
    qa_limited_ticket,
    qa_db_conn
):
    base_url = qa_config["TEST_BASE_URL"]
    event_id = qa_limited_ticket["event_id"]
    ticket_type_id = qa_limited_ticket["ticket_type_id"]
    quantity = 3

    # 1. 查询预订前库存
    inventory_before = get_inventory(qa_db_conn, ticket_type_id)

    # 2. 校验测试前置条件
    assert inventory_before["available"] < quantity
    assert inventory_before["held"] == 0
    assert quantity <= qa_limited_ticket["per_order_limit"]

    # 3. 构造幂等键、headers、payload
    idempotency_key = str(uuid.uuid4())
    url = f"{base_url}/api/v1/reservations/"
    headers = {
    **qa_headers,
    "Idempotency-Key": idempotency_key
}
    payload = {
    "event_id": event_id,
    "items": [
        {
            "ticket_type_id": ticket_type_id,
            "quantity": quantity
        }
    ]
}

    try:
        # 4. 发送 POST 请求
        response = requests.post(url,headers=headers,json=payload,timeout=10)

        # 5. 校验响应状态码
        assert response.status_code == 409,response.text

        # 6. 查询并比较库存
        inventory_after = get_inventory(qa_db_conn, ticket_type_id)
        assert inventory_after == inventory_before

        # 7. 查询预订记录并断言不存在
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )
        assert reservation is None
        print("\n错误响应:", response.json())
        print("预订前库存:", inventory_before)
        print("预订后库存:", inventory_after)
        print("预订记录:", reservation)

    finally:
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )

        if reservation is not None:
            if reservation["status"] == "ACTIVE":
                reservation_id = reservation["id"]
                cancel_url = (
                    f"{base_url}/api/v1/reservations/"
                    f"{reservation_id}/cancel/"
                )
                cancel_response = requests.post(
                    cancel_url,
                    headers=qa_headers,
                    timeout=10
                )
                assert cancel_response.status_code == 200

        assert get_inventory(
            qa_db_conn, ticket_type_id
        ) == inventory_before



#使用同一个测试函数，依次发送六种非法购票数量，验证系统拒绝请求且不改变数据库状态。
@pytest.mark.parametrize(
    "quantity, expected_message",
    [
        (-1, "Ensure this value is greater than or equal to 1."),
        (0, "Ensure this value is greater than or equal to 1."),
        (21, "Ensure this value is less than or equal to 20."),
        (1.5, "A valid integer is required."),
        ("abc", "A valid integer is required."),
        (None, "This field may not be null.")
    ]
)
def test_hold_invalid_quantity(
    qa_config,
    qa_headers,
    qa_general_ticket,
    qa_db_conn,
    quantity,
    expected_message
):
    base_url = qa_config["TEST_BASE_URL"]
    event_id = qa_general_ticket["event_id"]
    ticket_type_id = qa_general_ticket["ticket_type_id"]

    # 1. 查询预订前库存
    inventory_before = get_inventory(qa_db_conn, ticket_type_id)

    # 2. 校验测试前置条件
    assert inventory_before["held"] == 0

    # 3. 构造幂等键、headers、payload
    idempotency_key = str(uuid.uuid4())
    url = f"{base_url}/api/v1/reservations/"
    headers = {
        **qa_headers,
        "Idempotency-Key": idempotency_key
    }
    payload = {
        "event_id": event_id,
        "items": [
            {
                "ticket_type_id": ticket_type_id,
                "quantity": quantity
            }
        ]
    }

    try:
        # 4. 发送 POST 请求
        response = requests.post(url,headers=headers,json=payload,timeout=10)

        # 5. 校验响应状态码
        assert response.status_code == 400, response.text

        data = response.json()

        assert data["code"] == "invalid"
        assert data["message"] == "Validation error."

        error_message = data["details"]["items"]["0"]["quantity"][0]

        assert error_message == expected_message

        # 6. 查询并比较库存
        inventory_after = get_inventory(qa_db_conn, ticket_type_id)
        assert inventory_after == inventory_before

        # 7. 查询预订记录并断言不存在
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )
        assert reservation is None
        print("\n错误响应:", response.json())
        print("预订前库存:", inventory_before)
        print("预订后库存:", inventory_after)
        print("预订记录:", reservation)
        print(f"\n本次测试数量: {quantity!r}")

    finally:
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )

        if reservation is not None:
            if reservation["status"] == "ACTIVE":
                reservation_id = reservation["id"]
                cancel_url = (
                    f"{base_url}/api/v1/reservations/"
                    f"{reservation_id}/cancel/"
                )
                cancel_response = requests.post(
                    cancel_url,
                    headers=qa_headers,
                    timeout=10
                )
                assert cancel_response.status_code == 200

        assert get_inventory(
            qa_db_conn, ticket_type_id
        ) == inventory_before



#假设用户选择了演出 A，却在请求体中传入演出 B 的票种 ID。
def test_hold_ticket_event_mismatch(
    qa_config,
    qa_headers,
    qa_general_ticket,
    qa_limited_ticket,
    qa_db_conn
):
    base_url = qa_config["TEST_BASE_URL"]

    event_id = qa_general_ticket["event_id"]
    general_ticket_id = qa_general_ticket["ticket_type_id"]
    limited_ticket_id = qa_limited_ticket["ticket_type_id"]

    quantity = 1

    # 确认两场演出确实不同
    assert event_id != qa_limited_ticket["event_id"]

    # 1. 查询两种票的初始库存
    general_before = get_inventory(
        qa_db_conn, general_ticket_id
    )
    limited_before = get_inventory(
        qa_db_conn, limited_ticket_id
    )

    # 2. 校验测试前置条件
    assert general_before["held"] == 0
    assert general_before["available"] >= quantity
    assert limited_before["held"] == 0
    assert limited_before["available"] >= quantity

    # 3. 构造幂等键、headers、payload
    idempotency_key = str(uuid.uuid4())
    url = f"{base_url}/api/v1/reservations/"
    headers = {
        **qa_headers,
        "Idempotency-Key": idempotency_key
    }
    payload = {
        "event_id": event_id,
        "items": [
            {
                "ticket_type_id": limited_ticket_id,
                "quantity": quantity
            }
        ]
    }

    try:
        # 4. 发送 POST 请求
        response = requests.post(url,json=payload,headers=headers,timeout=10)

        # 5. 断言 HTTP 400
        assert response.status_code == 400
        data = response.json()
        expected_message = "Ticket type does not belong to this event."

        assert data["code"] == "invalid"
        assert data["message"] == expected_message
        assert data["details"]["non_field_errors"][0] == expected_message

        # 6. 查询两种票的库存并分别比较
        general_after = get_inventory(qa_db_conn, general_ticket_id)
        limited_after = get_inventory(qa_db_conn, limited_ticket_id)
        assert general_after == general_before
        assert limited_after == limited_before

        # 7. 校验预订记录不存在
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )
        assert reservation is None

        # 8. 打印错误响应
        print("\n错误响应:", data)
        print("演出A预订前库存:", general_before)
        print("演出A预订后库存:", general_after)
        print("演出B预订前库存:", limited_before)
        print("演出B预订后库存:", limited_after)
        print("预订记录:", reservation)

    finally:
        reservation = find_reservation(
            qa_db_conn,
            qa_config["TEST_EMAIL"],
            idempotency_key
        )

        if reservation is not None:
            if reservation["status"] == "ACTIVE":
                reservation_id = reservation["id"]
                cancel_url = (
                    f"{base_url}/api/v1/reservations/"
                    f"{reservation_id}/cancel/"
                )
                cancel_response = requests.post(
                    cancel_url,
                    headers=qa_headers,
                    timeout=10
                )
                assert cancel_response.status_code == 200

        assert get_inventory(
            qa_db_conn, general_ticket_id
        ) == general_before

        assert get_inventory(
            qa_db_conn, limited_ticket_id
        ) == limited_before


#即使演出还有剩余门票，如果演出已经结束，用户也不应该能够创建预订。
#测试数据准备检查
def test_closed_ticket_ready(
    qa_closed_ticket,
    qa_db_conn
):
    inventory = get_inventory(
        qa_db_conn,
        qa_closed_ticket["ticket_type_id"]
    )

    print("\n票种信息:", qa_closed_ticket)
    print("当前库存:", inventory)

    assert inventory["available"] >= 1
    assert inventory["held"] == 0

def test_hold_sales_closed(
    qa_config,
    qa_headers,
    qa_closed_ticket,
    qa_db_conn
):
    base_url = qa_config["TEST_BASE_URL"]
    event_id = qa_closed_ticket["event_id"]
    ticket_type_id = qa_closed_ticket["ticket_type_id"]
    quantity = 1
    inventory_before = get_inventory(qa_db_conn,ticket_type_id)
    assert qa_closed_ticket["status"] == "COMPLETED"
    assert inventory_before["available"] >= quantity
    assert inventory_before["held"] == 0
    idempotency_key = str(uuid.uuid4())
    url = f"{base_url}/api/v1/reservations/"
    headers = {
        **qa_headers,
        "Idempotency-Key": idempotency_key
    }
    payload = {
           "event_id": event_id,
           "items": [
               {
                   "ticket_type_id": ticket_type_id,
                   "quantity": quantity
               }
           ]
    }
    try:
        response = requests.post(url,json=payload,headers=headers,timeout=10)
        assert response.status_code == 409,response.text
        data = response.json()
        expected_message = "Ticket sales are closed for this event."

        assert data["code"] == "conflict"
        assert data["message"] == expected_message
        assert data["details"]["detail"] == expected_message
        inventory_after = get_inventory(qa_db_conn,ticket_type_id)
        assert inventory_before == inventory_after
        reservation = find_reservation(qa_db_conn,qa_config["TEST_EMAIL"],idempotency_key)
        assert reservation is None
        print("\n错误响应:", data)
        print("请求前库存:", inventory_before)
        print("请求后库存:", inventory_after)
        print("预订记录:", reservation)
    finally:
        reservation = find_reservation(qa_db_conn,qa_config["TEST_EMAIL"],idempotency_key)
        if reservation is not None:
            if reservation["status"] == "ACTIVE":
                reservation_id = reservation["id"]
                cancel_url = (f"{base_url}/api/v1/reservations/"
                              f"{reservation_id}/cancel/")
                cancel_response = requests.post(
                    cancel_url,headers=qa_headers,timeout=10
                )
                assert cancel_response.status_code == 200
                inventory_restored = get_inventory(qa_db_conn,ticket_type_id)
                assert inventory_restored == inventory_before
