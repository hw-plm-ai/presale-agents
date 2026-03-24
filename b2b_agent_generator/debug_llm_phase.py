import duckdb
import os
import ssl
import httpx
import json
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

# SSL Workaround
os.environ["PYTHONHTTPSVERIFY"] = "0"
ssl._create_default_https_context = ssl._create_unverified_context
_original_client_init = httpx.Client.__init__
def _patched_client_init(self, *args, **kwargs):
    kwargs.setdefault("verify", False)
    _original_client_init(self, *args, **kwargs)
httpx.Client.__init__ = _patched_client_init

def get_client():
    base_url = os.environ.get("OPENAI_BASE_URL")
    studio_id = os.environ.get("STUDIO_ID")
    headers = {}
    if studio_id: headers["X-Studio-Id"] = studio_id
    return OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=base_url,
        default_headers=headers,
        http_client=httpx.Client(verify=False)
    )

def test_llm_phase():
    print("Testing LLM Phase...")
    client = get_client()
    prompt = "Return a JSON list of 5 Swiss companies: [{\"Name\": \"ABB\", \"Industry\": \"Automation\", \"Revenue\": \"$30B\"}]. Return ONLY JSON."
    try:
        response = client.chat.completions.create(
            model="openai.gpt-4o",
            messages=[{"role": "user", "content": prompt}]
        )
        content = response.choices[0].message.content.strip()
        print(f"Raw Response: {content}")
        
        if "```json" in content: content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content: content = content.split("```")[1].split("```")[0].strip()
        
        data = json.loads(content)
        print(f"Parsed {len(data)} companies.")
        for co in data:
            print(f" - {co['Name']}")
    except Exception as e:
        print(f"Failed: {e}")

if __name__ == "__main__":
    test_llm_phase()
