import pytest
import requests


@pytest.mark.parametrize("city",
    ["Antananarivo","guangzhou","antananarivo","ANTANANARIVO"])

def test_event_city_db_consistency(city,db_conn):
    url="http://localhost:8000/api/v1/events/"
    response = requests.get(url, params={"city": city}, timeout=10)
    assert response.status_code==200
    data = response.json()
    api_count=data["count"]
    with db_conn.cursor() as cur:
        #接收两个参数(SQL语句, 参数元组)
        cur.execute( 
            """
            select count(*) as correct_events
            from events_event as e
            join venues_venue as v 
            on e.venue_id=v.id
            join organizations_organization as o
            on e.organization_id=o.id
            WHERE e.status IN ('PUBLISHED', 'COMPLETED', 'CANCELLED')
            AND o.status = 'ACTIVE'
            AND LOWER(v.city) = LOWER(%s);
            """,
            (city,)
        )
        result = cur.fetchone()
        db_count = result[0]
    assert api_count==db_count,(f"api_count{api_count},db_count{db_count}")