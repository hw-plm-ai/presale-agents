import duckdb
import os

db_path = 'companies.db'
if not os.path.exists(db_path):
    print(f"Database {db_path} not found.")
else:
    try:
        conn = duckdb.connect(db_path, read_only=True)
        count = conn.execute("SELECT count(*) FROM companies;").fetchone()[0]
        print(f"Total companies: {count}")
        
        results = conn.execute("SELECT Name, Sector, Revenue, PLM_Likelihood, MES_Likelihood, IOT_Likelihood FROM companies LIMIT 10;").fetchall()
        print(f"{'Name':<30} | {'Sector':<20} | {'Rev':<10} | {'PLM':<5} | {'MES':<5} | {'IOT':<5}")
        print("-" * 85)
        for row in results:
            print(f"{str(row[0]):<30} | {str(row[1]):<20} | {str(row[2]):<10} | {str(row[3]):<5} | {str(row[4]):<5} | {str(row[5]):<5}")
        conn.close()
    except Exception as e:
        print(f"Error: {e}")
