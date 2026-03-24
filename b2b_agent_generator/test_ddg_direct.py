"""Test direct DuckDuckGo HTML scraping."""
import httpx
import re

query = 'Bobst Group "CEO" site:linkedin.com/in'
print(f"Testing direct DDG HTML: {query}")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

try:
    r = httpx.get(f"https://html.duckduckgo.com/html/?q={query.replace(' ', '+')}", headers=headers, verify=False, timeout=12)
    print(f"Status: {r.status_code}")
    print(f"Content length: {len(r.text)}")
    
    # DDG HTML format: <a class="result__a" href="...">title</a>
    # <a class="result__url" href="...">url</a>
    # <a class="result__snippet" href="...">snippet</a>
    
    links = re.findall(r'href="(https?://[^"]+)"', r.text)
    print(f"Links found: {len(links)}")
    for l in links[:5]:
        print(f"  {l}")

    titles = re.findall(r'class="result__a"[^>]*>(.*?)</a>', r.text, re.DOTALL)
    print(f"Titles found: {len(titles)}")
    for t in titles[:3]:
        print(f"  {re.sub(r'<[^>]+>', '', t).strip()}")

except Exception as e:
    print(f"Error: {e}")
