#获取某个票种当前的数据库库存快照，用于验证业务操作前后的库存变化。
def get_inventory(conn, ticket_type_id):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
            capacity,held_count,sold_count,
            capacity - held_count - sold_count AS available
            FROM inventory_inventorybucket
            WHERE ticket_type_id = %s;
            """,(ticket_type_id,)
        )
        row = cur.fetchone()
        assert row is not None, f"未找到票种库存: {ticket_type_id}"
        return {
            "capacity":row[0],
            "held":row[1],
            "sold":row[2],
            "available":row[3]
        }
