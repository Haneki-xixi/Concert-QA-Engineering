# 自动化测试框架共享集合
import os

import pytest
from dotenv import load_dotenv

# 给需要它的测试函数提供登录接口 URL
@pytest.fixture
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