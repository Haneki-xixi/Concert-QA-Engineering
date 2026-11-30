#- db_conn：Pytest 自动注入的数据库连接对象，不需要手动调用。
#- db_conn.cursor()：调用连接对象的方法，创建数据库游标，所以需要括号。
def test_event_venue_integrity(db_conn):
    with db_conn.cursor() as cur:
        cur.execute("""
            SELECT COUNT(*)
            FROM events_event AS e
            LEFT JOIN venues_venue AS v
            ON e.venue_id = v.id
            WHERE v.id IS NULL
            AND e.venue_id IS NOT NULL;
            """)
        # 获取查询结果
        unmatched_count = cur.fetchone()[0]
    #断言：没有未关联场馆的演出，测试通过；存在，测试失败并显示数量。
    assert unmatched_count == 0, (
        f"发现 {unmatched_count} 场演出没有关联场馆"
    )