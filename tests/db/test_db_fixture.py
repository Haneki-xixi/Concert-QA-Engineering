# 测试函数能否通过 Fixture 获取并使用数据库连接。
def test_db_fixture(db_conn):
    with db_conn.cursor() as cur:#创建cur游标
        cur.execute("SELECT 1;") #执行一条最简单的 SQL 不依赖业务数据。
        result = cur.fetchone()

    assert result[0] == 1