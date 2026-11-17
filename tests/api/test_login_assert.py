import requests
import requests
from dotenv import load_dotenv

def test_login_with_valid_credentials(login_url,test_email,test_password):
    """验证正确账号密码可以登录。"""

    load_dotenv(".env", override=True)
    data = {
        "email": test_email,
        "password": test_password
    }

    # TODO 1：发送 POST 请求
    response = requests.post(login_url, json=data,timeout=10)
    # TODO 2：断言 HTTP 状态码为 200
    assert response.status_code == 200
    # TODO 3：将响应转换成 Python 字典
    result = response.json()
    # TODO 4：断言响应中包含 access 字段
    assert "access" in result
    # TODO 5：断言响应中包含 refresh 字段
    assert "refresh" in result


def test_login_with_trailing_email_space(login_url, test_email, test_password):
    """验证邮箱末尾带空格仍能登录。"""
    # TODO 1：给 test_email 末尾添加一个空格
    email_with_space = test_email + " "
    # TODO 2：构造 data 字典
    data = {"email":email_with_space ,
            "password":test_password}
    # TODO 3：发送 POST 请求
    response = requests.post(login_url,json=data,timeout=10)
    result = response.json()
    # TODO 4：断言 HTTP 200
    assert response.status_code == 200
    # TODO 5：断言响应包含 access 和 refresh
    assert "access"  in result
    assert "refresh"  in result