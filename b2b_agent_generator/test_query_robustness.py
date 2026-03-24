import os
import httpx
import ssl
from ddgs import DDGS

os.environ["PYTHONHTTPSVERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context
_original_client_init = httpx.Client.__init__
def _patched_client_init(self, *args, **kwargs):
    kwargs.setdefault("verify", False)
    _original_client_init(self, *args, **kwargs)
httpx.Client.__init__ = _patched_client_init

def test_search():
    queries = [
        '"Rockwell Automation" CEO site:linkedin.com',
        '"Rockwell Automation" CEO LinkedIn profile',
        'site:linkedin.com/in "Rockwell Automation" CEO'
    ]
    with DDGS() as ddgs:
        for q in queries:
            print(f"QUERY: {q}")
            try:
                res = list(ddgs.text(q, max_results=3))
                print(f"Found {len(res)} results")
                for r in res:
                    print("-", r.get("title"))
            except Exception as e:
                print("Failed:", e)

if __name__ == "__main__":
    test_search()
