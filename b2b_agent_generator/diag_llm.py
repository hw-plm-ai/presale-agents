import os
import httpx
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv(override=True)

# corporate SSL workaround
os.environ["PYTHONHTTPSVERIFY"] = "0"
import ssl
ssl._create_default_https_context = ssl._create_unverified_context

def test_llm(model_name):
    print(f"\n--- Testing model: {model_name} ---")
    studio_id = os.environ.get("STUDIO_ID")
    headers = {}
    if studio_id:
        headers["X-Studio-Id"] = studio_id
        print(f"Using Studio ID: {studio_id}")
        
    client = OpenAI(
        api_key=os.environ.get("OPENAI_API_KEY"),
        base_url=os.environ.get("OPENAI_BASE_URL"),
        default_headers=headers,
        http_client=httpx.Client(verify=False)
    )
    
    try:
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": "Say hello"}],
            max_tokens=10
        )
        print(f"SUCCESS: {response.choices[0].message.content}")
    except Exception as e:
        print(f"FAILED: {e}")

if __name__ == "__main__":
    # Test models from different providers confirmed in the list
    models_to_test = [
        "openai.gpt-4o", 
        "anthropic.claude-3-5-sonnet-20241022-v2:0", 
        "gemini-2.0-flash-001"
    ]
    for model in models_to_test:
        test_llm(model)
        
    # Also try to list models if supported
    print("\n--- Attempting to list models ---")
    try:
        client = OpenAI(
            api_key=os.environ.get("OPENAI_API_KEY"),
            base_url=os.environ.get("OPENAI_BASE_URL"),
            http_client=httpx.Client(verify=False)
        )
        models = client.models.list()
        print("Available models:")
        for m in models.data:
            print(f" - {m.id}")
    except Exception as e:
        print(f"List models failed: {e}")
