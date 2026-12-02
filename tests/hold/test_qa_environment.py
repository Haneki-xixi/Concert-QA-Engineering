import requests


def test_qa_environment(qa_config, qa_db_conn, qa_headers):
    response = requests.get(
        f"{qa_config['TEST_BASE_URL']}/api/health/",
        timeout=10,
    )

    assert response.status_code == 200

    with qa_db_conn.cursor() as cur:
        cur.execute("SELECT current_database();")
        assert cur.fetchone()[0] == "ticket_test"

    assert qa_headers["Authorization"].startswith("Bearer ")