#根据用户邮箱和幂等键查找预订记录
def find_reservation(conn, email, idempotency_key):
    # 1. 创建 cursor
    with conn.cursor() as cur:

    # 2. 执行参数化 SQL
        cur.execute(
                """
    SELECT r.id, r.status
    FROM reservations_reservation AS r
    INNER JOIN accounts_user AS u
    ON r.user_id = u.id
    WHERE u.email = %s
    AND r.idempotency_key = %s;
                """,(email,idempotency_key)
        )

    # 3. 获取 row
        row = cur.fetchone()

    # 4. 如果 row 为 None，返回 None
    if row is None:
        return None

    # 5. 否则返回预订信息字典
    return {
        "id": str(row[0]),
        "status": row[1]
    }