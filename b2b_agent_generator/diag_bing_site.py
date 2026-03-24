"""Test if Bing works with site: operator."""
import httpx
import re

query = 'site:linkedin.com "Bobst Group" CEO'
print(f"Testing Bing with site: {query}")

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9"
}
encoded_q = query.replace(' ', '+').replace('"', '%22')
url = f"https://www.bing.com/search?q={encoded_q}&count=5&setmkt=en-US&setlang=en"

try:
    r = httpx.get(url, headers=headers, verify=False, timeout=12)
    print(f"Status: {r.status_code}")
    print(f"Content length: {len(r.text)}")
    
    blocks = re.findall(r'<li class="b_algo">(.*?)</li>', r.text, re.DOTALL)
    print(f"Blocks found: {len(blocks)}")
    
    for i, block in enumerate(blocks[:3], 1):
        link_m = re.search(r'href="(https?://[^"]+)"', block)
        title_m = re.search(r'<a[^>]*>(.*?)</a>', block, re.DOTALL)
        href = link_m.group(1) if link_m else "N/A"
        title = re.sub(r'<[^>]+>', '', title_m.group(1)).strip() if title_m else "N/A"
        print(f"[{i}] {title}: {href}")
except Exception as e:
    print(f"Error: {e}")
