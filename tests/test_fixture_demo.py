# 第一个自动化测试框架基础
import pytest
@pytest.fixture
# Pytest 根据测试函数的参数名称寻找对应的 fixture，执行后把返回值传入测试函数。
def ticket_price():
    "提供一张演唱会门票的价格"
    return 680
def test_ticket_price(ticket_price):
    "验证门票价格为680"
    assert ticket_price == 680
def test_ticket_price_positive(ticket_price):
    "验证门票价格大于 0"
    assert ticket_price > 0