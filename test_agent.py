import urllib.request
import json


AGENT_SYSTEM_PROMPT = """
You are an AI Software Testing Agent.

Your responsibilities:
1. Understand the user's testing requirements.
2. Identify what needs to be tested.
3. Create a clear test plan.
4. Decide which testing tools are required.
5. Analyse test results.
6. Identify failures and explain them.

Do not invent test results.
If information is missing, ask for clarification.
"""


inspect_api_tool = [
    {
        "type": "function",
        "function": {
            "name": "inspect_api",
            "description": "Inspect the running FastAPI application and return its available endpoints.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    }
]


def ask_ollama(messages, tools=None):

    data = {
        "model": "qwen2.5:1.5b",
        "messages": messages,
        "tools": tools or [],
        "stream": False
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result["message"]
def inspect_api():

    url = "http://127.0.0.1:8081/openapi.json"

    request = urllib.request.Request(url)

    with urllib.request.urlopen(request) as response:
        api_spec = json.loads(response.read().decode("utf-8"))

    endpoints = []

    for path, methods in api_spec["paths"].items():

        for method in methods:

            endpoints.append({
                "path": path,
                "method": method.upper()
            })

    return endpoints

messages = [
    {
        "role": "system",
        "content": AGENT_SYSTEM_PROMPT
    },
    {
        "role": "user",
        "content": "Create a test plan for an Employee Management API. Include positive, negative and edge test scenarios."
    }
]

response = ask_ollama(messages,inspect_api_tool)

print("Testing Agent Response:")
print(response)

