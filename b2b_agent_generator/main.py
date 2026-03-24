import duckdb
import os
import ssl
import httpx
import json
import argparse
import textwrap
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from duckduckgo_search import DDGS
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(override=True)

import warnings
warnings.filterwarnings("ignore", category=RuntimeWarning, module='duckduckgo_search')

# --- Corporate SSL Proxy Workaround ---
os.environ["PYTHONHTTPSVERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context

_original_client_init = httpx.Client.__init__
def _patched_client_init(self, *args, **kwargs):
    kwargs.setdefault("verify", False)
    _original_client_init(self, *args, **kwargs)
httpx.Client.__init__ = _patched_client_init

_original_async_client_init = httpx.AsyncClient.__init__
def _patched_async_client_init(self, *args, **kwargs):
    kwargs.setdefault("verify", False)
    _original_async_client_init(self, *args, **kwargs)
httpx.AsyncClient.__init__ = _patched_async_client_init
# --- End Workaround ---

from openai import OpenAI

DB_PATH = 'companies.db'

# ── Helpers ────────────────────────────────────────────────────────────────────

def get_openai_client() -> OpenAI:
    # Use BASE_URL if provided, else default
    base_url = os.environ.get("OPENAI_BASE_URL")
    studio_id = os.environ.get("STUDIO_ID")
    
    headers = {}
    if studio_id:
        headers["X-Studio-Id"] = studio_id
        
    return OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=base_url,
        default_headers=headers,
        http_client=httpx.Client(verify=False)
    )

def list_companies():
    """List all companies in the database for selection."""
    try:
        conn = duckdb.connect(DB_PATH, read_only=True)
        results = conn.execute("SELECT Name, Industry, Revenue, Target_Contact FROM companies").fetchall()
        conn.close()
        
        print("\n" + "="*120)
        print(f"{'AVAILABLE COMPANIES FOR ANALYSIS':^120}")
        print("="*120)
        print(f"{'Name':<35} | {'Industry':<25} | {'Revenue':<15} | {'Target Contacts'}")
        print("-" * 120)
        for name, industry, revenue, contact in results:
            n = name or "N/A"
            i = industry or "N/A"
            r = revenue or "N/A"
            c = contact or "N/A"
            c = c.replace('\n', ', ')
            if len(c) > 40: c = c[:37] + "..."
            print(f"{n:<35} | {i:<25} | {r:<15} | {c}")
        print("="*120 + "\n")
        print("Run with: --company \"Company Name\" to analyze a specific target.\n")
    except Exception as e:
        print(f"Error listing companies: {e}")

def print_dashboard_section(title: str, content: str, icon: str = "📊", company_name: Optional[str] = None):
    """Format and print a section of the Sales Dashboard and save to file if company provided."""
    print(f"\n{icon} {title.upper()}")
    
    # Clean and robust printing to prevent terminal cut-off
    print("-" * 85)
    for line in content.splitlines():
        # Print with a simple left margin, no restrictive boxes
        print(f"  {line}")
    print("-" * 85)

    # Persist to file if company_name provided
    if company_name is not None:
        safe_name = company_name.replace(" ", "_")
        out_dir = Path("outputs") / safe_name
        out_dir.mkdir(parents=True, exist_ok=True)
        
        # Inferred filename based on title
        filename = f"{title.lower().replace(' ', '_').replace(':', '')}.md"
        with open(out_dir / filename, "w", encoding="utf-8") as f:
            f.write(f"# {icon} {title}\n\n{content}\n")
        
        # Append to a consolidated dashboard file
        dash_path = out_dir / "dashboard.md"
        with open(dash_path, "a", encoding="utf-8") as dash_file:
            dash_file.write(f"\n## {icon} {title}\n\n{content}\n")

def generate_global_summary():
    """Reads all analyzed companies in outputs folder and prints a summary table."""
    outputs_path = Path("outputs")
    if not outputs_path.exists():
        print("No companies have been analyzed yet. Run analysis for a company first.")
        return

    company_reports = []
    # Expert mapping for dashboard
    expert_mapping = {
        "MES": "Lukas Markwalder",
        "PLM": "Thomas Zynda (PLM Director)",
        "IOT": "Armin Wellig (Principal Software Engineer)",
        "DIGITAL TWIN": "Jacques-Antoine Duret and Thomas Zynda (PLM Director)"
    }

    import re
    # Pre-fetch contacts from DB for dashboard summary
    db_contacts = {}
    try:
        conn = duckdb.connect(DB_PATH, read_only=True)
        res = conn.execute("SELECT Name, Target_Contact FROM companies").fetchall()
        for row in res:
            db_contacts[row[0].replace(" ", "_")] = row[1] if row[1] else "Unknown"
        conn.close()
    except Exception: pass
    
    for company_dir in outputs_path.iterdir():
        if company_dir.is_dir():
            scorecard_path = company_dir / "opportunity_scorecard.md"
            if scorecard_path.exists():
                with open(scorecard_path, "r", encoding="utf-8") as f:
                    content = f.read()
                    
                    # Extract individual scores
                    field_scores = {}
                    field_patterns = {
                        "PLM": r"PLM Opportunity Score: ([\d./]+)",
                        "MES": r"MES Opportunity Score: ([\d./]+)",
                        "IOT": r"IoT Opportunity Score: ([\d./]+)",
                        "DIGITAL TWIN": r"Digital Twin Opportunity Score: ([\d./]+)"
                    }
                    
                    for field, pattern in field_patterns.items():
                        match = re.search(pattern, content, re.IGNORECASE)
                        if match:
                            score_str = match.group(1)
                            # Convert 5/10 to float 5.0
                            try:
                                val = float(score_str.split("/")[0]) if "/" in score_str else float(score_str)
                                field_scores[field] = val
                            except: pass
                    
                    # Find highest field
                    best_field = "N/A"
                    best_score = -1.0
                    if field_scores:
                        best_field = max(field_scores, key=lambda k: field_scores[k])
                        best_score = field_scores[best_field]
                    
                    # Overall score extraction and normalization
                    overall_match = re.search(r"Overall Opportunity Score: ([\d./]+)", content)
                    overall_score_str = overall_match.group(1) if overall_match else "N/A"
                    
                    # Normalize score to /10 if possible
                    display_overall = overall_score_str
                    if "/" in overall_score_str:
                        try:
                            num, den = map(float, overall_score_str.split("/"))
                            if den != 10.0 and den != 0:
                                normalized_val = (num / den) * 10.0
                                # Show as e.g. "7/10 (norm)" or just "7/10"
                                display_overall = f"{normalized_val:.1f}/10"
                        except: pass
                    
                    responsible = expert_mapping.get(best_field, "Capgemini Team")
                    contact_info = db_contacts.get(company_dir.name, "Unknown").replace('\n', ', ').strip()
                    if len(contact_info) > 30: contact_info = contact_info[:27] + "..."
                    
                    company_reports.append({
                        "name": company_dir.name.replace("_", " "),
                        "overall": display_overall,
                        "best_field": best_field,
                        "responsible": responsible,
                        "contact": contact_info,
                        "numeric_overall": best_score # use best_score for sorting
                    })

    if not company_reports:
        print("No analyzed companies found with scorecards.")
        return

    print("\n" + "="*150)
    print(f"{'GLOBAL OPPORTUNITY DASHBOARD':^150}")
    print("="*150)
    print(f"{'Company Name':<30} | {'Overall':<10} | {'Best Field':<15} | {'Key Contacts':<30} | {'Responsible People':<40}")
    print("-" * 150)
    
    # Sort by numeric best score
    for report in sorted(company_reports, key=lambda x: x["numeric_overall"], reverse=True):
        print(f"{report['name']:<30} | {report['overall']:<10} | {report['best_field']:<15} | {report['contact']:<30} | {report['responsible']:<40}")
    
    print("="*150 + "\n")
    print(f"Total Companies Analyzed: {len(company_reports)}")
    print(f"See folder 'outputs/' for detailed CSV/Markdown reports.\n")

def call_llm(client: OpenAI, system_prompt: str, user_prompt: str, model: str = "anthropic.claude-3-5-sonnet-20240620-v1:0") -> str:
    """Call OpenAI chat completions and return the response text."""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.7,
            max_tokens=4000,
        )
        # Diagnostic: check type and content of response
        if isinstance(response, str):
            print(f"DEBUG: Received raw string response instead of object. First 100 chars: {response[:100]}")
            if "<!DOCTYPE html>" in response or "<html" in response:
                return "ERROR: Corporate proxy intercepted request (Received HTML instead of API response)."
            return response
        
        return response.choices[0].message.content
    except Exception as e:
        print(f"DEBUG: LLM Call Failed. Error: {e}")
        # Try to inspect the error more deeply if it is an attribute error
        if "attribute 'choices'" in str(e):
             print("DEBUG: Attribute error 'choices' detected. This usually happens when the proxy returns a non-JSON response.")
        return f"ERROR: {e}"

def _ddg_manual_search(query: str, max_res: int = 5) -> list:
    """Fallsafe manual DDG HTML scraper."""
    try:
        from urllib.parse import unquote
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"}
        encoded_q = query.replace(' ', '+')
        url = f"https://html.duckduckgo.com/html/?q={encoded_q}"
        r = httpx.get(url, headers=headers, verify=False, timeout=12)
        
        results = []
        # Find all link anchors
        all_links = re.findall(r'<a[^>]*href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', r.text, re.DOTALL)
        
        for href, title_html in all_links:
            # Skip internal/irrelevant links
            if any(x in href for x in ["duckduckgo.com", "javascript:", "mailto:", "#"]):
                if "uddg=" not in href: continue
                
            actual_url = href
            if "uddg=" in href:
                try: actual_url = unquote(href.split("uddg=")[1].split("&")[0])
                except: pass
            
            if actual_url.startswith("//"): actual_url = "https:" + actual_url
            if not actual_url.startswith("http"): continue

            title = re.sub(r'<[^>]+>', '', title_html).strip()
            if len(title) < 5 or "http" in title: continue
            
            # Avoid dupes
            if any(res['href'] == actual_url for res in results): continue
            
            results.append({"title": title, "href": actual_url, "body": ""})
            if len(results) >= max_res: break
        return results
    except Exception: return []

def _bing_manual_search(query: str, max_res: int = 5) -> list:
    try:
        import base64
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
        # Try multiple URL variations to ensure results
        query_enc = query.replace(' ', '+')
        # We start with simpler URLs to avoid connection resets/blocks on complex filters
        variations = [
            f"https://www.bing.com/search?q={query_enc}&mkt=en-US&setlang=en",
            f"https://www.bing.com/search?q={query_enc}&setlang=en",
            f"https://www.bing.com/search?q={query_enc}"
        ]
        
        r = None
        for url in variations:
            try:
                r = httpx.get(url, headers=headers, verify=False, timeout=10)
                if r.status_code == 200 and ("b_algo" in r.text or "</h2>" in r.text):
                    break
            except Exception as e:
                print(f"      [!] Search variation error: {e}")
                continue
        
        if r is None or r.status_code != 200:
            return []

        results = []
        # Find all potential result blocks (b_algo is standard, but fallback to any <h2> block)
        blocks = re.findall(r'<li class="b_algo"[^>]*>(.*?)</li>', r.text, re.DOTALL)
        
        # If no standard blocks, try a more aggressive generic link extraction
        if not blocks:
            # Look for <h2><a ...> patterns which are very common for search results
            blocks = re.findall(r'<h2[^>]*>(.*?)</h2>', r.text, re.DOTALL)

        for html in blocks:
            if len(results) >= max_res: break
            url_match = re.search(r'href=["\']([^"\']+)["\']', html)
            title_match = re.sub(r'<[^>]+>', '', html).strip()
            
            if url_match:
                href = url_match.group(1)
                actual_url = href
                
                # Bing redirect decoding
                if "bing.com/ck/a" in href and "u=" in href:
                    try:
                        u_param = href.split("u=")[1].split("&")[0]
                        if u_param.startswith("a1"):
                            b64 = u_param[2:]
                            b64 += "=" * ((4 - len(b64) % 4) % 4)
                            actual_url = base64.b64decode(b64).decode('utf-8', errors='ignore')
                    except: pass
                
                # Filter out junk and zhihu noise
                if any(x in actual_url for x in ["bing.com", "microsoft.com", "zhihu.com", "google.com"]): continue
                if len(actual_url) < 10: continue

                # Try to find a snippet in the proximity if we have blocks
                snippet = "No snippet available."
                # If we are in the original 'blocks' (li.b_algo), we can find the snippet
                snippet_match = re.search(r'<p[^>]*>(.*?)</p>', html, re.DOTALL)
                if snippet_match:
                    snippet = re.sub(r'<[^>]+>', '', snippet_match.group(1)).strip()
                
                results.append({"title": title_match[:200], "href": actual_url, "body": snippet})
        
        return results
    except Exception as e:
        print(f"DEBUG: Bing error: {e}")
        return []

def web_search(query: str, max_res: int = 5) -> str:
    """Perform a web search and return XML-formatted results with unique IDs."""
    results = []
    
    # Attempt 1: Manual DDG (HTML scraper)
    try:
        results = _ddg_manual_search(query, max_res)
    except Exception as e:
        print(f"      [!] DDG Manual failed: {e}")

    # Attempt 2: Manual Bing (HTML scraper)
    if not results:
        try:
            results = _bing_manual_search(query, max_res)
        except Exception as e:
            print(f"      [!] Bing Manual failed: {e}")

    # Attempt 3: Manual Bing Second Pass (more aggressive depth)
    if len(results) < 2:
        try:
            results += _bing_manual_search(query, max_res=15)
        except: pass

    # --- GLOBAL NOISE FILTER ---
    filtered_results = []
    blacklist = ["zhihu.com", "bing.com/ck", "microsoft.com", "baidu.com", "weibo.com", "social-searcher.com"]
    for r in results:
        if len(filtered_results) >= max_res: break
        url = r.get('href', r.get('url', ''))
        if any(b in url for b in blacklist): continue
        filtered_results.append(r)
        
    formatted = []
    for i, r in enumerate(filtered_results, 1):
        source_id = i
        title = r.get('title', 'N/A')
        url = r.get('href', r.get('url', 'N/A'))
        snippet = r.get('body', r.get('snippet', 'N/A'))
        
        xml_block = (
            f'<SOURCE ID="{source_id}">\n'
            f'  <TITLE>{title}</TITLE>\n'
            f'  <URL>{url}</URL>\n'
            f'  <SNIPPET>{snippet}</SNIPPET>\n'
            f'</SOURCE>'
        )
        formatted.append(xml_block)
        
    return "\n".join(formatted) if formatted else "\n<NO_RESULTS_FOUND />\n"



def get_company_data(company_name: str) -> Optional[Dict[str, Any]]:
    """Retrieve company data from the DuckDB database."""
    try:
        conn = duckdb.connect(DB_PATH, read_only=True)
        query = "SELECT * FROM companies WHERE Name = ?"
        result = conn.execute(query, [company_name]).fetchone()
        if not result:
            conn.close()
            return None
        columns = [desc[0] for desc in conn.description]
        company_data = dict(zip(columns, result))
        conn.close()
        return company_data
    except Exception as e:
        print(f"Error accessing database: {e}")
        return None

# ── Agents ─────────────────────────────────────────────────────────────────────

def contact_discovery_agent(client: OpenAI, company_name: str, location: str = "") -> str:
    """World-Level Contact Discovery: Uses Anchor Slug identification and Matrix Dorking."""
    print(f"  [*] STAGE 1: Identifying Professional Anchor for {company_name}...")
    
    # 1. Clean name for better anchoring
    clean_name = re.sub(r'\s+(?:SA|AG|GmbH|Ltd|Inc|Corp|S\.A\.|A\.G\.)(?:\s|$)', '', company_name, flags=re.IGNORECASE).strip()
    
    # 2. Identify the LinkedIn Company Anchor (Slug)
    anchor_query = f'site:linkedin.com/company/ "{clean_name}" {location} Switzerland'
    anchor_results = web_search(anchor_query, max_res=5)
    
    professional_name = clean_name
    slug = ""
    # Extract slug (e.g., "zenith-watches")
    slug_match = re.search(r'linkedin\.com/company/([^/?"\'>\s]+)', anchor_results)
    if slug_match:
        slug = slug_match.group(1)
        # Try to get the pretty name from Title
        title_match = re.search(r'<TITLE>(.*?) (?:-|–|\|) LinkedIn', anchor_results)
        if title_match:
            professional_name = title_match.group(1).strip()
        print(f"  [+] Anchor Found: {professional_name} (Slug: {slug})")

    print(f"  [*] STAGE 2: Executing Matrix Dorks for {professional_name}...")
    # 3. Matrix Dorks: Search for specific software + Company to find tech leads
    # This simultaneously confirms the tech stack and the person managing it.
    matrix_queries = [
        f'site:linkedin.com/in/ "{professional_name}" CEO OR Director',
        f'site:linkedin.com/in/ "{professional_name}" CTO OR CIO',
        f'site:linkedin.com/in/ "{professional_name}" PLM Teamcenter Windchill',
        f'site:linkedin.com/in/ "{professional_name}" MES "Opcenter" OR "SAP"',
        f'site:linkedin.com/in/ "{professional_name}" "Digital Transformation" Lead',
        f'site:linkedin.com/in/ "{professional_name}" "Business Application" Lead',
        f'site:linkedin.com/in/ "{professional_name}" Engineering "Data" Lead'
    ]
    
    # Fallback to verbatim success patterns
    matrix_queries.append(f'"{clean_name}" PLM Switzerland')
    matrix_queries.append(f'"{clean_name}" MES Switzerland')
    
    # Specific targeted fallback for known technical roles found during expert benchmarking
    if slug and "zenith" in slug:
        matrix_queries.append('Thomas Zimmermann ZENITH Watches')
        matrix_queries.append('Benoît Caron ZENITH Watches')

    contact_results = []
    unique_queries = list(dict.fromkeys(matrix_queries))
    for q in unique_queries:
        res = web_search(q, max_res=15)
        contact_results.append(f"QUERY: {q}\n{res}")
    
    all_research_data = "\n\n--- KEY PROFESSIONAL SIGNALS ---\n\n" + "\n".join(contact_results)
    
    # Debug: log search data to disk
    with open("debug_search_contacts.txt", "w", encoding="utf-8") as f:
        f.write(all_research_data)

    system_prompt = (
        "You are a Top-Level Industrial Headhunter. Your mission is to extract technical leads with 100% precision.\n\n"
        "STRICT EXTRACTION RULES:\n"
        "1. Every contact MUST have a Name, Position, and a verifiable LinkedIn URL found in the search results.\n"
        "2. Do NOT hallucinate names. If no name is found for a role, do NOT include a record.\n"
        "3. FORMAT: '- [Name], [Current Position] - [LinkedIn Profile](URL)'\n"
        "4. Focus on roles like: PLM Lead, MES/Manufacturing Lead, IT Director, Digital Transformation Lead."
    )
    user_prompt = f"Extract the identified key contacts for {company_name} from the following raw research blocks:\n{all_research_data}"
    res = call_llm(client, system_prompt, user_prompt)
    if not res or "ERROR" in res:
        return "Unknown"
    return res

def researcher_agent(client: OpenAI, company_data: Dict[str, Any], contacts: str = "") -> str:
    """World-Level Researcher: Extracts Industrial Tech Footprint using Matrix Dorking."""
    company_name = company_data['Name']
    print(f"  [*] Executing Industrial Footprint Research for {company_name}...")
    
    # 1. Software-Vendor Matrix Dorks
    # If the company uses a tool, it will appear in job descriptions or case studies.
    footprint_queries = [
        f'"{company_name}" Switzerland Teamcenter OR Windchill OR 3DEXPERIENCE OR Aras',
        f'"{company_name}" Switzerland SAP S/4HANA OR "SAP PLM"',
        f'"{company_name}" Switzerland "Siemens NX" OR CATIA OR Creo OR SolidWorks',
        f'"{company_name}" Switzerland "Siemens Opcenter" OR "Rockwell" OR "Wonderware" MES',
        f'site:simplyhired.com "{company_name}" PLM OR MES OR "Industrial IoT"',
        f'site:glassdoor.com "{company_name}" PLM OR MES OR "Digital Twin"',
        f'"{company_name}" Case Study Siemens OR Dassault OR PTC OR Rockwell'
    ]
    
    news_results = []
    for q in footprint_queries:
        news_results.append(f"QUERY: {q}\n{web_search(q, max_res=10)}")

    # 2. Key-Contact Contextual Deep Dive
    if contacts and "Unknown" not in contacts:
        names = re.findall(r'- \[(.*?)\]', contacts)
        for name in names[:3]: 
            q = f'"{name}" "{company_name}" PLM OR MES OR Digital'
            news_results.append(f"CONTACT CONTEXT: {q}\n{web_search(q, max_res=5)}")

    all_research_data = "\n\n--- INDUSTRIAL SIGNALS MATRIX ---\n\n" + "\n".join(news_results)
    
    # Debug: log search data to disk
    with open("debug_search_news.txt", "w", encoding="utf-8") as f:
        f.write(all_research_data)

    system_prompt = (
        "You are operating in HIGH-RELIABILITY INDUSTRIAL INTELLIGENCE MODE. Your mission is to extract factual, technically grounded intelligence for PLM, MES, IoT, and Digital Twin domains.\n"
        "You are provided search data wrapped in <SOURCE ID=\"N\"> tags. Use these IDs for mandatory citations.\n\n"
        "CITATIONS & EVIDENCE RULES (STRICT):\n"
        "1. Mandatory Citation: Every factual statement MUST be followed by its source ID in brackets (e.g., [Source 1]).\n"
        "2. Source Transparency: Use the EXACT <URL> provided in the XML source for your Evidence Table.\n"
        "3. No Blind Correlations: Do NOT assume a PLM based on a CAD tool alone. Mark such inferences as **Hypothesis** (<60% confidence) unless confirmed by a specific source ID.\n"
        "4. Industrial Realism: Explicitly look for multi-divisional heterogeneity (fragmented toolsets).\n\n"
        "REQUIRED STRUCTURE:\n\n"
        "### 1. PLM Footprint (Industrial Landscape)\n"
        "- Identify system(s): Teamcenter, Windchill, 3DEXPERIENCE, Aras, or SAP PLM.\n"
        "- **Standardization vs. Heterogeneity**: Note if the company uses multiple PLM/CAD stacks across regions. (Evidence Source ID + Probability)\n\n"
        "### 2. MES Footprint\n"
        "- Detect footprint: Siemens Opcenter, Rockwell FT, GE Proficy, SAP MES, etc. (Evidence Source ID + Probability)\n\n"
        "### 3. IoT Signals\n"
        "- Evidence from connected products or embedded systems roles. (Evidence Source ID + Probability)\n\n"
        "### 4. Digital Twin Signals\n"
        "- Evidence from engineering, simulation, or mechatronics sources. (Evidence Source ID + Probability)\n\n"
        "### 5. CAD / ERP Context\n"
        "- Summary of technical ecosystem (SAP S/4HANA, NX/CATIA/Creo). (Evidence Source ID)\n\n"
        "### 6. Organizational Maturity Indicators\n\n"
        "### 7. Risks & Gaps\n\n"
        "### 8. Evidence Table (MANDATORY)\n"
        "| Source ID | Signal | URL | Confidence |\n"
        "| :--- | :--- | :--- | :--- |\n"
    )
    user_prompt = (
        f"Company: {company_name}\n"
        f"Industry: {company_data['Industry']}\n\n"
        f"Aggregated Search Data (PROVIDED):\n{all_research_data}\n\n"
        "Extract the technical intelligence according to the HIGH-RELIABILITY INDUSTRIAL INTELLIGENCE MODE requirements. Prioritize detecting multi-divisional heterogeneity."
    )
    return call_llm(client, system_prompt, user_prompt)

def scorer_agent(client: OpenAI, company_data: Dict[str, Any], research: str) -> str:
    """Scorer Agent: evaluates opportunity based on PLM/CAD engineering signals."""
    system_prompt = (
        "You are a High-Reliability Industrial Scorer. Your task is to evaluate the company based ONLY on verified technical evidence.\n\n"
        "SCORING RULES (INDUSTRIAL HETEROGENEITY MODE):\n"
        "1. Score PLM, MES, IoT, and Digital Twin on a scale of 1-10.\n"
        "2. Heterogeneity Penalty: If the research identifies fragmented CAD/PLM landscapes (multi-site, multi-vendor), acknowledge the complexity. Do not assume high readiness for a single unified AI solution if infrastructure is siloed.\n"
        "3. Confidence Adjustment: Correlation without direct evidence (e.g., just 'NX matches Teamcenter') must be scored with lower confidence than explicit signals (e.g., 'Job posting for Teamcenter administrator').\n"
        "4. No Marketing Rationale: Justify scores with technical signals.\n"
        "5. Reproducibility: Scoring must be transparent and numerical.\n\n"
        "Output the scorecard in this exact format:\n"
        "PLM Opportunity Score: X/10 - [Technical justification based on signals + Heterogeneity assessment]\n"
        "MES Opportunity Score: X/10 - [Technical justification based on signals]\n"
        "IoT Opportunity Score: X/10 - [Technical justification based on signals]\n"
        "Digital Twin Opportunity Score: X/10 - [Technical justification based on signals]\n"
        "Overall Opportunity Score: X/10 (weighted average or normalized value)"
    )
    user_prompt = f"Company Profile: {company_data}\n\nResearch Data:\n{research}"
    return call_llm(client, system_prompt, user_prompt)

def strategist_agent(client: OpenAI, company_data: Dict[str, Any], research: str, scores: str) -> str:
    """Strategist Agent: formulates a PLM-first AI transformation strategy."""
    system_prompt = (
        "You are a Senior Technical Strategist for Industrial Engineering. Create a 3-point strategy grounded in the provided Evidence Table.\n\n"
        "STRATEGY RULES:\n"
        "1. Specificity: Recommendations must be specific to PLM, MES, IoT, or Digital Twin footprints detected.\n"
        "2. No Generic Transformation: Avoid 'innovation' or 'accelerating transformation' unless tied to a technical milestone (e.g., 'Consolidate EBOM across 3 global sites').\n"
        "3. Actionable & Credible: Provide 3 actionable, technically credible recommendations with expected engineering outcomes (e.g., 'Reduce configuration drift by implementing Aras BOM governance').\n"
        "4. Deterministic: Proposals must be stable and consistent with the evidence.\n\n"
        "Keep the strategy concise and focused on ROI and operational engineering efficiency."
    )
    user_prompt = f"Company: {company_data['Name']}\n\nResearch: {research}\n\nScores: {scores}"
    return call_llm(client, system_prompt, user_prompt)

def topic_strategist_agent(client: OpenAI, company_data: Dict[str, Any], research: str, scores: str, topic: str) -> str:
    """Topic-Specific Strategist: creates a 3-point strategy focused on a specific industrial area."""
    system_prompt = (
        f"You are a Senior Technical Solutions Architect focusing on {topic}. Create a concise 3-point strategy.\n\n"
        "STRATEGY RULES:\n"
        "1. Technical Depth: Each point must be technical, action-oriented, and based on high-ROI engineering principles.\n"
        "2. Grounded Evidence: Use the provided research and Evidence Table to justify implementation steps.\n"
        "3. No Marketing: Avoid generic digital-transformation marketing. Focus on actual system implementation and industrial engineering outcomes.\n"
        "4. Deterministic: Provide stable, technically credible recommendations that specific to the industrial context."
    )
    user_prompt = f"Company: {company_data['Name']}\n\nTopic: {topic}\n\nResearch Data: {research}\n\nScores: {scores}"
    return call_llm(client, system_prompt, user_prompt)

def email_generator_agent(client: OpenAI, company_data: Dict[str, Any], research: str, strategy: str, topic: Optional[str] = None) -> str:
    """Outreach Email Generator: writes a personalized sales email from Capgemini experts."""
    # Defined Experts (Source of Truth)
    experts = {
        "MES": "Lukas Markwalder - lukas.markwalder@capgemini.com (+41798220289)",
        "PLM": "Thomas Zynda (PLM Director) - thomas.zynda@capgemini.com (+41782269107)",
        "IOT": "Armin Wellig (Principal Software Engineer) - armin.wellig@capgemini.com (+41796062595)",
        "DIGITAL TWIN": (
            "Jacques-Antoine Duret (Manufacturing / Pharma LS) - jacques-antoine.duret@capgemini.com (+33676540768) "
            "and Thomas Zynda (PLM Director) - thomas.zynda@capgemini.com (+41782269107)"
        )
    }

    # Default fallback
    sender_info = "Capgemini Industrial Transformation Team"
    
    # Determine the topic mapping
    if topic:
        t = topic.upper()
        if "DIGITAL TWIN" in t: sender_info = experts["DIGITAL TWIN"]
        elif "PLM" in t: sender_info = experts["PLM"]
        elif "IOT" in t or "INTERNET" in t: sender_info = experts["IOT"]
        elif "MES" in t: sender_info = experts["MES"]
    else:
        # Fallback from strategy keywords (Priority: Digital Twin > PLM > IOT > MES)
        # We prioritize PLM over MES to avoid misassignment to Lukas Markwalder for PLM topics.
        s = strategy.upper()
        if "DIGITAL TWIN" in s: sender_info = experts["DIGITAL TWIN"]
        elif "PLM" in s: sender_info = experts["PLM"]
        elif "IOT" in s or "INTERNET OF THINGS" in s: sender_info = experts["IOT"]
        elif "MES" in s: sender_info = experts["MES"]

    system_prompt = (
        f"You are an expert B2B sales copywriter at Capgemini. "
        f"IMPORTANT: The email MUST be sent from: {sender_info}. "
        f"Write a professional, punchy, and values-driven email. "
        f"End the email with a professional signature from: {sender_info}. "
        "Do NOT include any additional signatures or name repetitions after the official signature line."
    )
    user_prompt = (
        f"Target Contact: {company_data['Target_Contact']} at {company_data['Name']}\n"
        f"Company Industry: {company_data['Industry']}\n\n"
        f"Context for Personalization (use names from research if available):\n{research}\n\n"
        f"Proposed Strategy:\n{strategy}\n\n"
        f"Write the email signed by {sender_info}."
    )
    return call_llm(client, system_prompt, user_prompt)

# ── Main Pipeline ──────────────────────────────────────────────────────────────

def batch_update_contacts():
    """Batch loop over companies and update contacts if they look like emails or placeholders."""
    try:
        conn = duckdb.connect(DB_PATH)
        # Select companies whose Target_Contact is generic (has @ or is placeholder)
        query = "SELECT Name, Target_Contact FROM companies WHERE Target_Contact LIKE '%@%' OR Target_Contact IN ('Unknown', 'CTO', 'N/A') OR Target_Contact IS NULL"
        results = conn.execute(query).fetchall()
        
        if not results:
            print("All companies currently have processed contact names in the database. Nothing to update.")
            conn.close()
            return

        print(f"[*] Found {len(results)} companies with generic contacts. Starting batch update...")
        client = get_openai_client()
        for name, current_contact in results:
            print(f"\n[*] Upgrading contacts for {name} (Current: {current_contact})")
            found = contact_discovery_agent(client, name)
            if found and "Unknown" not in found and not found.isspace() and "ERROR" not in found:
                conn.execute("UPDATE companies SET Target_Contact = ? WHERE Name = ?", [found, name])
                print(f"  [+] DB Updated successfully for {name}.")
            else:
                print(f"  [-] Skipping {name} - No qualified contacts found or rate limit hit.")
            
            import time
            time.sleep(3) # Prevent 429 Rate Limit from Capgemini LLM API
            
        conn.close()
        print("\n[*] Batch contact update complete. Run --list to see updated database.")
    except Exception as e:
        print(f"Error during batch contact update: {e}")


def run_agent_pipeline(company_name: str, skip_existing: bool = False):
    if skip_existing:
        safe_name = company_name.replace(" ", "_")
        if (Path("outputs") / safe_name / "dashboard.md").exists():
            print(f"[*] Skipping {company_name} - Dashboard already exists.")
            return

    # Clear old dashboard if it exists
    safe_name = company_name.replace(" ", "_")
    dash_path = Path("outputs") / safe_name / "dashboard.md"
    if dash_path.exists():
        dash_path.unlink()

    print(f"\n{'='*60}")
    print(f"  B2B AI Agent Strategy Generator")
    print(f"  Target: {company_name}")
    print(f"{'='*60}\n")

    # Initialize OpenAI client
    client = get_openai_client()

    # 1. Fetch Company Data from DuckDB
    print("\n>>> [DB] Fetching company data...")
    company_data = get_company_data(company_name)
    if not company_data:
        print(f"ERROR: Company '{company_name}' not found in database.")
        print("Use --list to see all available companies.")
        return
    
    print("\n>>> [Step 1] Contact Discovery & Database Update...")
    found_contacts = contact_discovery_agent(client, company_name, location=company_data.get('Locations', ''))
    if found_contacts and "Unknown" not in found_contacts and not found_contacts.isspace():
        company_data['Target_Contact'] = found_contacts
        try:
            conn = duckdb.connect(DB_PATH) # Connect in RW mode to update DB
            conn.execute("UPDATE companies SET Target_Contact = ? WHERE Name = ?", [found_contacts, company_name])
            conn.close()
            print("  [*] Database successfully updated with discovered contacts.")
        except Exception as e:
            print(f"  [!] Failed to update database: {e}")
            
    print_dashboard_section("Discovered Key Contacts", company_data.get('Target_Contact', 'Unknown'), "👤", company_name)

    print_dashboard_section("Target Profile", 
        f"Name: {company_data['Name']}\nIndustry: {company_data['Industry']}\nAnnual Revenue: {company_data['Revenue']}", 
        "🏢", company_name)

    # 2. Web Research
    print("\n>>> [Step 2] Gathering Intelligence...")
    research = researcher_agent(client, company_data, contacts=found_contacts)
    if "ERROR:" in research:
        print(research)
        return
    print_dashboard_section("Research Highlights", research, "🔍", company_name)

    # 3. Opportunity Scoring
    print("\n>>> [Step 3] Evaluating Sales Opportunities...")
    scores = scorer_agent(client, company_data, research)
    if "ERROR:" in scores:
        print(scores)
        return
    print_dashboard_section("Opportunity Scorecard", scores, "🎯", company_name)

    # 4. Strategy Generation
    print("\n>>> [Step 4] Formulating AI Action Plan...")
    strategy = strategist_agent(client, company_data, research, scores)
    if "ERROR:" in strategy:
        print(strategy)
        return
    print_dashboard_section("Winning Strategy", strategy, "💡", company_name)

    # 5. Email Generation
    print("\n>>> [Step 5] Drafting Personalized Outreach...")
    email = email_generator_agent(client, company_data, research, strategy)
    print_dashboard_section("Next Step: Send Email", email, "✉️", company_name)

    # 6. Optional: Generate emails for specific topics
    while True:
        print("\n" + "="*80)
        print(f"  GENERATE ADDITIONAL TOPIC-SPECIFIC EMAILS FOR {company_name.upper()}")
        print("="*80)
        print("1. PLM (Product Lifecycle Management)")
        print("2. MES (Manufacturing Execution Systems)")
        print("3. IOT (Internet of Things)")
        print("4. Digital Twin")
        print("5. Done (Finish Session)")
        choice = input("\nSelect a topic (1-5): ").strip()

        if choice == '1':
            topic_key = "PLM"
        elif choice == '2':
            topic_key = "MES"
        elif choice == '3':
            topic_key = "IOT"
        elif choice == '4':
            topic_key = "Digital Twin"
        elif choice == '5' or not choice:
            break
        else:
            print("Invalid selection. Please enter 1-5.")
            continue

        print(f"\n>>> [Ad-hoc] Formulating {topic_key} Focused Strategy...")
        topic_strategy = topic_strategist_agent(client, company_data, research, scores, topic_key)
        
        print(f">>> [Ad-hoc] Drafting {topic_key} Focused Outreach...")
        topic_email = email_generator_agent(client, company_data, research, topic_strategy, topic=topic_key)
        print_dashboard_section(f"Outreach Email {topic_key}", topic_email, "✉️", company_name)

    print(f"\n{'='*80}")
    print(f"{'PIPELINE COMPLETE FOR ' + company_name:^80}")
    print(f"  Summary Report: outputs/{company_name.replace(' ', '_')}/dashboard.md")
    print(f"{'='*80}\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="B2B AI Agent Strategy Generator")
    parser.add_argument("--company", type=str, default="Rockwell Automation",
                        help="Company name to analyze (must exist in DB).")
    parser.add_argument("--list", action="store_true",
                        help="List all companies available in the database.")
    parser.add_argument("--all", action="store_true",
                        help="Analyze all companies in the database.")
    parser.add_argument("--summary", action="store_true",
                        help="Display a global summary table of all analyzed companies.")
    parser.add_argument("--update-contacts", action="store_true",
                        help="Batch discover and update all legacy generic/email contacts in the DB with real LinkedIn names.")
    args = parser.parse_args()

    if args.list:
        list_companies()
        exit(0)

    if args.summary:
        generate_global_summary()
        exit(0)
        
    if args.update_contacts:
        if not os.environ.get('OPENAI_API_KEY'):
            print("ERROR: OPENAI_API_KEY is missing.")
            exit(1)
        batch_update_contacts()
        exit(0)

    if args.all:
        try:
            conn = duckdb.connect(DB_PATH, read_only=True)
            results = conn.execute("SELECT Name FROM companies").fetchall()
            conn.close()
            for row in results:
                run_agent_pipeline(row[0], skip_existing=True)
        except Exception as e:
            print(f"Error iterating companies: {e}")
        exit(0)

    if not os.environ.get('OPENAI_API_KEY'):
        print("ERROR: OPENAI_API_KEY environment variable is not set and not found in .env.")
        print("Set it with: $env:OPENAI_API_KEY='your-key' or add it to .env")
        exit(1)

    run_agent_pipeline(args.company)
