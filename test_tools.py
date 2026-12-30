import json
import urllib.request

data = {
    "model": "qwen2.5:1.5b",
    "messages": [
        {
            "role": "user",
            "content": "Find employees in the API department. Use search_employees."
        }
    ],
    "tools": [
        {
            "type": "function",
            "function": {
                "name": "search_employees",
                "description": "Search employees by department name.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "department": {
                            "type": "string"
                        }
                    },
                    "required": ["department"]
                }
            }
        }
    ],
    "stream": False
}

request = urllib.request.Request(
    "http://localhost:11434/api/chat",
    data=json.dumps(data).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST"
)

with urllib.request.urlopen(request) as response:
    result = json.loads(response.read().decode("utf-8"))

print(json.dumps(result, indent=4))