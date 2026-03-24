import sqlite3
import os

db_path = 'companies.db'
if not os.path.exists(db_path):
    print(f"Database {db_path} not found.")
else:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT count(*) FROM companies;")
        count = cursor.fetchone()[0]
        print(f"Total companies: {count}")
        
        cursor.execute("SELECT * FROM companies LIMIT 5;")
        rows = cursor.fetchall()
        for row in rows:
            print(row)
    except sqlite3.OperationalError as e:
        print(f"Error: {e}")
    conn.close()
