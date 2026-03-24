from ddgs import DDGS
import json
import os
import httpx
import ssl

# --- Corporate SSL Proxy Workaround ---
os.environ["PYTHONHTTPSVERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context
_original_client_init = httpx.Client.__init__
def _patched_client_init(self, *args, **kwargs):
    kwargs.setdefault("verify", False)
    _original_client_init(self, *args, **kwargs)
httpx.Client.__init__ = _patched_client_init

def test_search():
    print("Testing DDGS Search...")
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text("top manufacturing companies in switzerland", max_results=5))
            print(f"Found {len(results)} results.")
            for i, r in enumerate(results):
                print(f"{i+1}. {r.get('title')}")
    except Exception as e:
        print(f"Search failed: {e}")

if __name__ == "__main__":
    test_search()
