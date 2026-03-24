import os
import httpx
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(override=True)

studio_id = os.environ.get("STUDIO_ID") or "hongywan"
headers = {"X-Studio-Id": studio_id}

client = OpenAI(
    api_key=os.environ.get("OPENAI_API_KEY"),
    base_url=os.environ.get("OPENAI_BASE_URL"),
    default_headers=headers,
    http_client=httpx.Client(verify=False)
)

try:
    print(f"Testing with Studio ID: {studio_id}")
    response = client.chat.completions.create(
        model="openai.gpt-4o",
        messages=[{"role": "user", "content": "Tell me 5 Swiss companies in one line each."}],
        max_tokens=200
    )
    print("SUCCESS!")
    print(response.choices[0].message.content)
except Exception as e:
    print(f"FAILED: {e}")
