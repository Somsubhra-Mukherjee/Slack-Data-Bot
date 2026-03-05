import psycopg2

def get_connection():
    return psycopg2.connect(
        dbname="analytics",
        user="somsubhramukherjee",
        host="localhost",
        port="5432"
    )

def run_query(sql: str):
    
    if not sql.strip().lower().startswith("select"):
        raise ValueError("Only SELECT queries allowed")

    conn = get_connection()
    with conn:
        with conn.cursor() as cur:
            cur.execute(sql)
            rows = cur.fetchall()
            columns = [desc[0] for desc in cur.description]
    conn.close()
    return columns, rows