"""Test better LinkedIn queries for Bing."""
import httpx
import re

def _bing_search(query: str, max_res: int = 5):
    bing_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    encoded_q = query.replace(' ', '+')
    url = f"https://www.bing.com/search?q={encoded_q}&count={max_res}&setmkt=en-US&setlang=en"
    r = httpx.get(url, headers=bing_headers, verify=False, timeout=12)
    return r.text

queries = [
    'Bobst Group "LinkedIn" CEO',
    'Bobst Group CEO profile linkedin.com',
    'Bobst Group CEO inurl:linkedin.com/in'
]

for q in queries:
    print(f"=== Testing: {q} ===")
    html = _bing_search(q)
    # count how many times "linkedin.com/in" appears
    matches = re.findall(r'linkedin\.com/in/[^"\'\s<>]+', html)
    print(f"  Found {len(matches)} LinkedIn profiles")
    for m in matches[:3]:
        print(f"    {m}")
    print()
