#自动检查整个数据库中的库存与票种关联关系，防止后续系统更新或业务操作导致跨演出的错误库存关联
def test_inventory_ticket_type_integrity(db_conn):
    with db_conn.cursor() as cur:
        cur.execute(
            """
            select count(*) as wrong_count
            from inventory_inventorybucket as i
            inner join events_eventtickettype as t
            on i.ticket_type_id = t.id
            where i.event_id <> t.event_id;
            """
        )
        wrong_count = cur.fetchone()[0]
        assert wrong_count == 0,f'具体异常数量为{wrong_count}'