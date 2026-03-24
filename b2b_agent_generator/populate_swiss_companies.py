import duckdb
import os
import ssl
import httpx
import json
import time
import re
from dotenv import load_dotenv
from openai import OpenAI
from duckduckgo_search import DDGS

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
    base_url = os.environ.get("OPENAI_BASE_URL")
    studio_id = os.environ.get("STUDIO_ID") or "hongywan"
    headers = {}
    if studio_id: headers["X-Studio-Id"] = studio_id
    return OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=base_url,
        default_headers=headers,
        http_client=httpx.Client(verify=False)
    )

def ensure_db():
    conn = duckdb.connect('companies.db')
    conn.execute("""
        CREATE TABLE IF NOT EXISTS companies (
            ID INTEGER PRIMARY KEY,
            Name VARCHAR,
            Industry VARCHAR,
            Sector VARCHAR,
            Employees VARCHAR,
            Revenue VARCHAR,
            Locations VARCHAR,
            RD_in_CH VARCHAR,
            Factory_in_CH VARCHAR,
            PLM_Installed VARCHAR,
            PLM_Likelihood VARCHAR,
            PLM_Maturity VARCHAR,
            MES_Installed VARCHAR,
            MES_Likelihood VARCHAR,
            MES_Adoption VARCHAR,
            IOT_Installed VARCHAR,
            IOT_Likelihood VARCHAR,
            IoT_Readiness VARCHAR,
            Target_Contact VARCHAR
        )
    """)
    conn.close()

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
            # Map new fields to old ones for compatibility
            industry = co.get("Industry") or co.get("Sector", "Industrial")
            plm_mat = co.get("PLM_Maturity") or co.get("PLM_Likelihood", "Med")
            mes_adp = co.get("MES_Adoption") or co.get("MES_Likelihood", "Med")
            iot_read = co.get("IoT_Readiness") or co.get("IOT_Likelihood", "Med")
            
            conn.execute("""
                INSERT INTO companies 
                (ID, Name, Industry, Sector, Employees, Revenue, Locations, RD_in_CH, Factory_in_CH, 
                 PLM_Installed, PLM_Likelihood, PLM_Maturity, 
                 MES_Installed, MES_Likelihood, MES_Adoption, 
                 IOT_Installed, IOT_Likelihood, IoT_Readiness, Target_Contact) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                curr_id, 
                name, 
                industry,
                co.get("Sector", "Industrial"),
                co.get("Employees", "Unknown"),
                co.get("Revenue", "Unknown"),
                co.get("Locations", "Switzerland"),
                co.get("RD_in_CH", "Unknown"),
                co.get("Factory_in_CH", "Unknown"),
                co.get("PLM_Installed", "Unknown"),
                co.get("PLM_Likelihood", "Med"),
                plm_mat,
                co.get("MES_Installed", "Unknown"),
                co.get("MES_Likelihood", "Med"),
                mes_adp,
                co.get("IOT_Installed", "Unknown"),
                co.get("IOT_Likelihood", "Med"),
                iot_read,
                co.get("Target_Contact", "CTO")
            ))
            added += 1
    conn.close()
    return added

def main():
    print("--- Swiss Company Population System ---")
    ensure_db()
    client = get_client()
    
    # Phase 1: Direct LLM Knowledge (Very reliable in restricted networks)
    print("\n[Phase 1] Using LLM Internal Knowledge (Multiple Batches)...")
    
    categories = [
        "Mechanical Engineering & Automation",
        "Medtech & Pharmaceuticals",
        "Food & Beverage & Chemicals",
        "Watchmaking & Precision Instruments",
        "Energy, Construction & Infrastructure"
    ]
    
    for cat in categories:
        print(f"  [*] Fetching companies for category: {cat}")
        # Use three small batches per category to reach ~30 companies safely
        for batch_num in range(3):
            print(f"    Batch {batch_num + 1}...")
            prompt = (
                f"Generate a detailed list of exactly 10 prominent Swiss companies in the {cat} sector. "
                "For each, provide: Name, Sector, Employees, Revenue, Locations, RD_in_CH, Factory_in_CH, "
                "PLM_Installed, PLM_Likelihood, MES_Installed, MES_Likelihood, IOT_Installed, IOT_Likelihood, Target_Contact. "
                "Return the result as a raw JSON list of objects: [{\"Name\": \"...\", \"Sector\": \"...\", ...}]. "
                "Ensure the JSON is wrapped in a markdown code block: ```json ... ```"
            )
            
            for attempt in range(3):
                try:
                    response = client.chat.completions.create(
                        model="anthropic.claude-3-5-sonnet-20240620-v1:0",
                        messages=[{"role": "user", "content": prompt}],
                        max_tokens=4000,
                        timeout=90.0
                    )
                    content = response.choices[0].message.content.strip()
                    
                    # Robust JSON extraction
                    json_str = ""
                    match = re.search(r"```json\s*(.*?)\s*```", content, re.DOTALL)
                    if match:
                        json_str = match.group(1)
                    else:
                        match = re.search(r"\[\s*\{.*\}\s*\]", content, re.DOTALL)
                        if match:
                            json_str = match.group(0)
                        else:
                            json_str = content
                    
                    data = json.loads(json_str)
                    companies = []
                    if isinstance(data, list):
                        companies = data
                    elif isinstance(data, dict):
                        for val in data.values():
                            if isinstance(val, list):
                                companies = val
                                break
                    
                    if not companies:
                        print(f"      [!] No companies found, attempt {attempt + 1}")
                        continue

                    added = populate_db(companies)
                    print(f"      Added {added} companies.")
                    break
                except Exception as e:
                    print(f"      Attempt {attempt + 1} failed: {e}")
                    time.sleep(2)
            else:
                print(f"    [!] All attempts failed for Batch {batch_num + 1}.")

    # Phase 2: Targeted Web Search for additional context or more firms
    print("\n[Phase 2] Attempting Targeted Web Search (Extension)...")
    queries = [
        "top mechanical engineering companies switzerland revenue",
        "industrial automation companies switzerland",
        "Swiss medtech manufacturers list"
    ]
    
    for query in queries:
        print(f"  [*] Searching: {query}")
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=10))
            if results:
                print(f"    Found {len(results)} search results. Attempting extraction...")
                context = "\n".join([f"{r.get('title')}: {r.get('body')}" for r in results])
                
                sprompt = "Extract 5-10 Swiss industrial companies from this text. Provide Name, Industry, Revenue as JSON list."
                res = client.chat.completions.create(
                    model="anthropic.claude-3-5-sonnet-20240620-v1:0",
                    messages=[{"role": "system", "content": sprompt}, {"role": "user", "content": context}]
                )
                
                txt = res.choices[0].message.content.strip()
                if "```json" in txt: txt = txt.split("```json")[1].split("```")[0].strip()
                elif "```" in txt: txt = txt.split("```")[1].split("```")[0].strip()
                
                cos = json.loads(txt)
                added = populate_db(cos)
                print(f"    Added {added} companies from search results.")
            else:
                print("    No search results.")
        except Exception as e:
            print(f"    Search/Extraction failed: {e}")
        
    # Final count
    conn = duckdb.connect('companies.db')
    cnt = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    conn.close()
    print(f"\n[!] Mission Complete. Total Swiss companies in database: {cnt}")

if __name__ == "__main__":
    main()
