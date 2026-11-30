
import requests

def test_event_count_consistency(db_conn):

    response = requests.get("http://localhost:8000/api/v1/events/", timeout=10)
    assert response.status_code == 200

    data = response.json()
    api_count = data["count"]
    print(api_count)

    with db_conn.cursor() as cur:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM events_event AS e
            INNER JOIN organizations_organization AS o
            ON e.organization_id = o.id
            WHERE e.status IN ('PUBLISHED', 'COMPLETED', 'CANCELLED')
            AND o.status = 'ACTIVE';
            """
        )
        result = cur.fetchone()
        db_count = result[0]
        print(db_count)

    assert api_count == db_count, (f"演出数量不一致：API={api_count}, DB={db_count}")