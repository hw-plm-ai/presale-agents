import os
import httpx
import json
from dotenv import load_dotenv

load_dotenv()

api_key = os.environ.get("OPENAI_API_KEY")
base_url = os.environ.get("OPENAI_BASE_URL").rstrip('/')

def test_raw_completion(model_name):
    print(f"\n--- Testing Raw Completion: {model_name} ---")
    url = f"{base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": "Hello"}],
        "max_tokens": 5
    }
    
    try:
        with httpx.Client(verify=False) as client:
            response = client.post(url, headers=headers, json=payload)
            print(f"Status Code: {response.status_code}")
            print(f"Response Headers: {json.dumps(dict(response.headers), indent=2)}")
            print(f"Response Body: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

def test_raw_models_list():
    print(f"\n--- Testing Raw Models List ---")
    url = f"{base_url}/models"
    headers = {
        "Authorization": f"Bearer {api_key}"
    }
    
    try:
        with httpx.Client(verify=False) as client:
            response = client.get(url, headers=headers)
            print(f"Status Code: {response.status_code}")
            print(f"Response Headers: {json.dumps(dict(response.headers), indent=2)}")
            # Only print first 200 chars of body
            print(f"Response Body: {response.text[:200]}...")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_raw_models_list()
    test_raw_completion("openai.gpt-4o")
