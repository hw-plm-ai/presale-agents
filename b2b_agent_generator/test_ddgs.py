try:
    from duckduckgo_search import DDGS
    print("duckduckgo_search.DDGS imported")
except ImportError:
    print("duckduckgo_search.DDGS failed")

try:
    from ddgs import DDGS
    print("ddgs.DDGS imported")
except ImportError:
    print("ddgs.DDGS failed")
