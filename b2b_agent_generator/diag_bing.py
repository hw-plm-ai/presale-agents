"""Diagnostic for Bing search in main.py."""
import sys
import os
import re
import httpx

# Add current dir to path to import from main
sys.path.append(os.getcwd())

from main import _bing_search

query = "Bobst Group CEO linkedin.com/in"
print(f"Testing Bing fallback for: {query}")
results = _bing_search(query, max_res=5)

if not results:
    print("FAILED: No results returned from _bing_search")
    # Let's see what the HTML actually looks like
    bing_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    encoded_q = query.replace(' ', '+')
    url = f"https://www.bing.com/search?q={encoded_q}&count=5&setmkt=en-US&setlang=en"
    try:
        r = httpx.get(url, headers=bing_headers, verify=False, timeout=15, follow_redirects=True)
        print(f"Status Code: {r.status_code}")
        print(f"HTML Preview (first 500 chars): {r.text[:500]}")
        print(f"Contains 'b_algo'? {'b_algo' in r.text}")
        print(f"Contains 'li'? {'<li' in r.text}")
    except Exception as e:
        print(f"Request failed: {e}")
else:
    print(f"SUCCESS: Found {len(results)} results")
    for i, r in enumerate(results, 1):
        print(f"[{i}] {r['title']}")
        print(f"    URL: {r['href']}")
