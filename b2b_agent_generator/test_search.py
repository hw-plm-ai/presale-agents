"""Final Bing search implementation test."""
import os, ssl, httpx, re
os.environ["PYTHONHTTPSVERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context

def bing_search(query, max_results=5):
    """Search using Bing and return formatted results."""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept-Language": "en-US,en;q=0.9"
    }
    try:
        encoded_q = query.replace(' ', '+')
        url = f"https://www.bing.com/search?q={encoded_q}&count={max_results}&setmkt=en-US&setlang=en"
        r = httpx.get(url, headers=headers, verify=False, timeout=15, follow_redirects=True)
        
        results = []
        algo_blocks = r.text.split('class="b_algo"')
        
        for block in algo_blocks[1:max_results+1]:
            # Title from first <a> tag
            h2_m = re.search(r'<a[^>]*>(.*?)</a>', block, re.DOTALL)
            title = re.sub(r'<[^>]+>', '', h2_m.group(1)).strip() if h2_m else ""
            
            # URL from <cite> tag - Bing shows the actual URL here
            cite_m = re.search(r'<cite>(.*?)</cite>', block, re.DOTALL)
            cite_text = re.sub(r'<[^>]+>', '', cite_m.group(1)).strip() if cite_m else ""
            # Reconstruct actual URL from cite
            actual_url = cite_text.replace(" › ", "/").replace(" ›", "")
            if actual_url and not actual_url.startswith("http"):
                actual_url = "https://" + actual_url
            
            # Snippet from <p> or class="b_lineclamp"
            snippet_m = re.search(r'class="b_lineclamp[^"]*"[^>]*>(.*?)</(?:p|div|span)>', block, re.DOTALL)
            if not snippet_m:
                snippet_m = re.search(r'<p[^>]*>(.*?)</p>', block, re.DOTALL)
            snippet = re.sub(r'<[^>]+>', '', snippet_m.group(1)).strip() if snippet_m else ""
            
            if title:
                results.append({"title": title, "href": actual_url, "body": snippet})
        
        return results
    except Exception as e:
        print(f"Bing search error: {e}")
        return []

# Test 1: LinkedIn contacts
print("=== LinkedIn Contact Search ===")
results = bing_search("Stadler Rail CEO site:linkedin.com", max_results=5)
for r in results:
    print(f"  Title: {r['title']}")
    print(f"  URL:   {r['href']}")
    print(f"  Body:  {r['body'][:100]}")
    print()

# Test 2: News
print("\n=== News Search ===")
results = bing_search("Stadler Rail PLM strategy news", max_results=5)
for r in results:
    print(f"  Title: {r['title']}")
    print(f"  URL:   {r['href']}")
    print(f"  Body:  {r['body'][:100]}")
    print()

# Test 3: LinkedIn with /in/ filter
print("\n=== LinkedIn /in/ Search ===")
results = bing_search("Stadler Rail CTO site:linkedin.com/in", max_results=5)
for r in results:
    print(f"  Title: {r['title']}")
    print(f"  URL:   {r['href']}")
    print()
