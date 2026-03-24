import duckdb
import os
import ssl
import httpx
import json
import time
import re
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(override=True)

# --- Corporate SSL Proxy Workaround ---
os.environ["PYTHONHTTPSVERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context
_original_client_init = httpx.Client.__init__
def _patched_client_init(self, *args, **kwargs):
    kwargs.setdefault("verify", False)
    _original_client_init(self, *args, **kwargs)
httpx.Client.__init__ = _patched_client_init

def get_client():
    studio_id = os.environ.get("STUDIO_ID") or "hongywan"
    headers = {"X-Studio-Id": studio_id}
    return OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=os.environ.get("OPENAI_BASE_URL"),
        default_headers=headers,
        http_client=httpx.Client(verify=False)
    )

def populate_db(companies):
    conn = duckdb.connect('companies.db')
    res = conn.execute("SELECT MAX(ID) FROM companies").fetchone()
    curr_id = res[0] if res[0] is not None else 0
    added = 0
    for co in companies:
        name = co.get("Name")
        if not name: continue
        exists = conn.execute("SELECT 1 FROM companies WHERE LOWER(Name) = LOWER(?)", [name]).fetchone()
        if not exists:
            curr_id += 1
            industry = co.get("Industry") or co.get("Sector", "Industrial")
            conn.execute("""
                INSERT INTO companies 
                (ID, Name, Industry, Sector, Employees, Revenue, Locations, RD_in_CH, Factory_in_CH, 
                 PLM_Installed, PLM_Likelihood, PLM_Maturity, 
                 MES_Installed, MES_Likelihood, MES_Adoption, 
                 IOT_Installed, IOT_Likelihood, IoT_Readiness, Target_Contact) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (curr_id, name, industry, co.get("Sector", "Industrial"),
                  co.get("Employees", "N/A"), co.get("Revenue", "N/A"), co.get("Locations", "Switzerland"),
                  co.get("RD_in_CH", "N/A"), co.get("Factory_in_CH", "N/A"),
                  co.get("PLM_Installed", "N/A"), co.get("PLM_Likelihood", "Med"), co.get("PLM_Likelihood", "Med"),
                  co.get("MES_Installed", "N/A"), co.get("MES_Likelihood", "Med"), co.get("MES_Likelihood", "Med"),
                  co.get("IOT_Installed", "N/A"), co.get("IOT_Likelihood", "Med"), co.get("IOT_Likelihood", "Med"),
                  co.get("Target_Contact", "CTO")))
            added += 1
    conn.close()
    return added

if __name__ == "__main__":
    client = get_client()
    print("--- Finalizing Population (Batch >100) ---")
    prompt = "Generate 15 more Swiss industrial companies (different from ABB, Nestlé, Rolex, Novartis). Return as JSON format ```json ... ``` with Name, Sector, etc."
    try:
        response = client.chat.completions.create(
            model="openai.gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=2000
        )
        content = response.choices[0].message.content
        match = re.search(r"\[\s*\{.*\}\s*\]", content, re.DOTALL)
        if match:
            companies = json.loads(match.group(0))
            added = populate_db(companies)
            print(f"Added {added} final companies.")
    except Exception as e:
        print(f"Final batch failed: {e}")
