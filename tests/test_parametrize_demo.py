# 第一个参数化测试
import pytest
#声明参数化测试，指定参数名
@pytest.mark.parametrize(
        "price,expected",
    #把三组数据传给函数，每一组参数都会生成一条独立的测试用例
    #id为参数指定显示名称
        [
        pytest.param(100, True, id="valid-price"),
        pytest.param(0, False, id="zero-price"),
        pytest.param(-10, False, id="negative-price"),
    ]
)

def test_ticket_price(price,expected):
    """验证票价是否大于零。"""
    assert (price > 0) == expected