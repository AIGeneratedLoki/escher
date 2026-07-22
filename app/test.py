import requests
try:
    response = requests.post("http://127.0.0.1:1234/v1/chat/completions", 
                             json={"model": "gemma-4-e4b", "messages": [{"role": "user", "content": "hi"}]}, 
                             timeout=20)
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Error: {e}")