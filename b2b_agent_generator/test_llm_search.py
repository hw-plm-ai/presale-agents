"""Test the LLM's response to actual search data."""
import os, ssl, httpx, re
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(override=True)

# Main web_search function copy (the robust one)
def _bing_search(query: str, max_res: int = 5) -> list:
    try:
        bing_headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept-Language": "en-US,en;q=0.9"
        }
        encoded_q = query.replace(' ', '+')
        url = f"https://www.bing.com/search?q={encoded_q}&count={max_res}&setmkt=en-US&setlang=en"
        r = httpx.get(url, headers=bing_headers, verify=False, timeout=12, follow_redirects=True)
        results = []
        blocks = re.findall(r'class="b_algo[^"]*".*?>(.*?)</li>', r.text, re.DOTALL)
        if not blocks: blocks = re.split(r'b_algo', r.text)[1:]
        for block in blocks[:max_res]:
            link_m = re.search(r'href="(https?://[^"]*?)"[^>]*>(.*?)</a>', block, re.DOTALL)
            if not link_m: continue
            actual_url = link_m.group(1).split('"')[0]
            title_html = link_m.group(2)
            title = re.sub(r'<[^>]+>', '', title_html).strip()
            snippet_m = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL)
            snippet = re.sub(r'<[^>]+>', '', snippet_m.group(1)).strip() if snippet_m else ""
            if "bing.com/ck/a" in actual_url:
                cite_m = re.search(r'<cite>(.*?)</cite>', block, re.DOTALL)
                if cite_m:
                    cite_text = re.sub(r'<[^>]+>', '', cite_m.group(1)).strip()
                    actual_url = cite_text.replace(" › ", "/").replace(" ›", "").strip()
                    if not actual_url.startswith("http"): actual_url = "https://" + actual_url
            if (title or actual_url) and "bing.com" not in actual_url:
                results.append({"title": title or "Source", "href": actual_url or "N/A", "body": snippet})
        return results
    except Exception: return []

def web_search(query: str, max_res: int = 5) -> str:
    results = _bing_search(query, max_res)
    if results:
        formatted = []
        for r in results:
            formatted.append(f"Title: {r.get('title', 'N/A')}\nURL: {r.get('href', 'N/A')}\nSnippet: {r.get('body', 'N/A')}\n")
        return "\n".join(formatted)
    return ""

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    base_url=os.environ.get("OPENAI_BASE_URL"),
    default_headers={"STUDIO_ID": os.environ.get("STUDIO_ID", "")}
)

company_name = "Bobst Group"
q = f"{company_name} CEO linkedin.com/in"
search_data = web_search(q)
print(f"--- SEARCH DATA ---\n{search_data}\n")

system_prompt = (
    "You are an expert market researcher. Extract names, titles, and LinkedIn URLs from the search data. "
    "If using internal knowledge fallback, you MUST omit URLs."
)
user_prompt = f"Company: {company_name}\n\nSearch Data:\n{search_data}"

response = client.chat.completions.create(
    model="anthropic.claude-3-5-sonnet-20240620-v1:0",
    messages=[
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt}
    ],
    temperature=0
)

print(f"--- LLM RESPONSE ---\n{response.choices[0].message.content}")
