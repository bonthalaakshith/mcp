
import json
import urllib.request

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from mcp import Client

app = FastAPI()


# 1. Request schema
class ChatRequest(BaseModel):
    question: str


# 2. Send request to Ollama
def ask_ollama(messages, ollama_tools):

    data = {
        "model": "qwen2.5:1.5b",
        "messages": messages,
        "tools": ollama_tools,
        "stream": False
    }

    request = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request) as response:
        result = json.loads(
            response.read().decode("utf-8")
        )

    print("RAW OLLAMA RESPONSE:", result)
    return result["message"]


# 3. Home endpoint
@app.get("/")
def home():

    return {
        "message": "AI Assistant Backend is running"
    }



def detect_intent(question: str):

    question = question.lower()

    if any(word in question for word in [
        "employee", "employees", "department", "staff"
    ]):
        return "employee"

    elif any(word in question for word in [
        "pod", "pods", "kubernetes", "cluster"
    ]):
        return "devops"

    else:
        return "general"
# 4. Chat endpoint
@app.post("/chat")



async def chat(request: ChatRequest):
    intent = detect_intent(request.question)

    print("Detected intent:", intent)
    # Connect to both MCP Servers
    async with (
        Client("http://127.0.0.1:8000/mcp") as employee_client,
        Client("http://127.0.0.1:8002/mcp") as devops_client
    ):

        # Discover Employee MCP tools
        employee_result = await employee_client.list_tools()

        # Discover DevOps MCP tools
        devops_result = await devops_client.list_tools()

        print(
            "Employee tools:",
            [tool.name for tool in employee_result.tools]
        )

        print(
            "DevOps tools:",
            [tool.name for tool in devops_result.tools]
        )

        # 5. Convert tools into Ollama format
        ollama_tools = []

        # Store which MCP Server owns each tool
        tool_clients = {}

        # Collect tools from both MCP Servers
        if intent == "employee":
            servers = [
                (employee_client, employee_result.tools)
            ]

        elif intent == "devops":
            servers = [
                (devops_client, devops_result.tools)
            ]

        else:
            servers = []

        for mcp_client, tools in servers:

            for tool in tools:

                ollama_tools.append({
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.input_schema
                    }
                })

                # Map tool name to its MCP Client
                tool_clients[tool.name] = mcp_client
        print(json.dumps(ollama_tools, indent=4))
        # 6. Initial conversation
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an AI assistant. "
                        "Use available tools when required. "
                        "Use tool results as the only source of truth for employee and Kubernetes records. "
                        "Never add or invent records that were not returned by a tool. "
                        "For general questions, answer directly."

                )
            },
            {
                "role": "user",
                "content": request.question
            }
        ]

        # 7. Ask Qwen
        message = ask_ollama(messages, ollama_tools)

        print("Initial Qwen response:", message)

        # 8. Maximum tool execution rounds
        max_rounds = 5
        current_round = 0

        # 9. Execute tools while Qwen requests them
        while message.get("tool_calls"):

            current_round += 1

            # Prevent infinite tool execution
            if current_round > max_rounds:

                return {
                    "question": request.question,
                    "answer": (
                        message.get("content") or
                        "Maximum tool execution rounds reached. "
                        "Unable to complete the request."
                    )
                }

            # Preserve Qwen's tool-call message
            messages.append(message)

            # Execute requested tools
            for tool_call in message["tool_calls"]:

                tool_name = tool_call["function"]["name"]

                arguments = tool_call["function"]["arguments"]

                print("Selected tool:", tool_name)
                print("Tool arguments:", arguments)

                # Find which MCP Server owns this tool
                mcp_client = tool_clients.get(tool_name)

                if mcp_client is None:

                    raise HTTPException(
                        status_code=400,
                        detail=f"Unknown tool: {tool_name}"
                    )

                # Execute tool on the correct MCP Server
                tool_result = await mcp_client.call_tool(
                    tool_name,
                    arguments
                )

                # Check MCP execution errors
                if tool_result.is_error:

                    raise HTTPException(
                        status_code=502,
                        detail=(
                            f"MCP tool execution failed: {tool_name}"
                        )
                    )

                # Extract result text
                result_text = "\n".join(
                    item.text
                    for item in tool_result.content
                    if hasattr(item, "text")
                )

                print("MCP result:", result_text)

                # Handle empty results
                if not result_text or result_text.strip() == "[]":

                    return {
                        "question": request.question,
                        "answer": (
                            "No matching records were found."
                        )
                    }

                # Add MCP result to conversation
                messages.append({
                    "role": "tool",
                    "tool_name": tool_name,
                    "content": result_text
                })

            # Ask Qwen again after tool execution
            message = ask_ollama(
                messages,
                ollama_tools
            )

        # 10. Return final answer
        answer = message.get("content", "")

        return {
            "question": request.question,
            "answer": answer
        }
