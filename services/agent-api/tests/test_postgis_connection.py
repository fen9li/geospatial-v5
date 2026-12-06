import psycopg2
import os

def test_postgis_connection():
    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "postgis"),
        database="postgis",
        user="postgres",
        password="postgres",
        port=5432
    )

    cur = conn.cursor()
    cur.execute("SELECT 1;")
    result = cur.fetchone()

    assert result[0] == 1

    cur.close()
    conn.close()