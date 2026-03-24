import duckdb
import os

DB_PATH = 'companies.db'

def setup_database():
    print(f"Initializing database at {DB_PATH}...")
    
    # Connect to DuckDB (creates the file if it doesn't exist)
    conn = duckdb.connect(DB_PATH)
    
    # Create the companies table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS companies (
            ID INTEGER, 
            Name VARCHAR, 
            Industry VARCHAR, 
            Revenue VARCHAR, 
            Target_Contact VARCHAR, 
            IoT_Readiness VARCHAR, 
            PLM_Maturity VARCHAR, 
            MES_Adoption VARCHAR
        )
    ''')
    
    # Clear existing data just in case
    conn.execute('DELETE FROM companies')
    
    # Insert sample data based on the provided architecture
    sample_data = [
        (1, 'Rockwell Automation', 'Manufacturing Tech', '$9.06B', 'CTO', 'High', 'High', 'High'),
        (2, 'Caterpillar', 'Heavy Machinery', '$59.4B', 'VP of Eng', 'Med', 'High', 'Med'),
        (3, 'Emerson Electric', 'Automation', '$19.6B', 'CIO', 'High', 'Med', 'High'),
        (4, 'John Deere', 'Agriculture Equip', '$52.6B', 'Head of IT', 'High', 'High', 'High'),
        (5, 'Fastenal', 'Industrial Dist', '$7.3B', 'VP Supp Chain', 'Low', 'Low', 'Low')
    ]
    
    conn.executemany('''
        INSERT INTO companies 
        (ID, Name, Industry, Revenue, Target_Contact, IoT_Readiness, PLM_Maturity, MES_Adoption) 
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', sample_data)
    
    print("Sample companies inserted successfully.")
    
    # Verify insertion
    result = conn.execute('SELECT * FROM companies').fetchall()
    print(f"Total companies in database: {len(result)}")
    
    conn.close()
    print("Database setup complete.")

if __name__ == '__main__':
    setup_database()
