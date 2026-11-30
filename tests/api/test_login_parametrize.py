import pytest
import requests

@pytest.mark.parametrize(
    "invalid_field",   #指定参数名
    ["email","password",]) #测试数据

def test_login_required_fields(login_url,test_email,test_password,invalid_field):
    """验证登录接口拒绝空邮箱或空密码。"""
    data = {
        "email": test_email,
        "password": test_password
    }
    # 动态修改字典data，字典有键值对
    # 当 invalid_field == "email"：data["email"] = ""
    data[invalid_field] = ""
    response = requests.post(login_url,json=data,timeout=10)
    result = response.json()
    assert response.status_code == 400
    assert result["code"] == "invalid"
    assert invalid_field in result["details"]


@pytest.mark.parametrize(
    "case_name",
    [
        pytest.param("wrong_password",id="LOGIN-003"),
        pytest.param("invalid_email",id="LOGIN-005"),
        pytest.param("changed_password_case", id="LOGIN-006"),
    ]
)

def test_login_authentication_failure(login_url,test_email,test_password,case_name):
    """验证不同错误凭据均无法登录。"""
    data = {
        "email": test_email,
        "password": test_password
    }
    # TODO 1：根据 case_name 修改测试数据
    # wrong_password：使用一个固定的错误密码
    # invalid_email：将邮箱修改为 "abc"
    # changed_password_case：将密码修改为 swapcase() 后的结果
    if case_name == "wrong_password":
        data["password"] = "definitely-wrong-password"

    elif case_name == "invalid_email":
        data["email"] = "abc"

    elif case_name == "changed_password_case":
        data["password"] = test_password.swapcase()
        assert data["password"] != test_password

    # TODO 2：发送 POST 请求
    response = requests.post(login_url,json=data,timeout=10)
    result = response.json()
    # TODO 3：检查状态码为 401
    assert response.status_code == 401
    # TODO 4：检查 code 为 authentication_failed
    assert result["code"] == "authentication_failed"
    # TODO 5：检查响应不包含 access 和 refresh
    assert "access" not in result
    assert "refresh" not in result

