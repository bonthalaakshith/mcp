
import asyncio
import json
import urllib.request

from mcp import Client


OLLAMA_URL = "http://localhost:11434/api/chat"
MCP_URL = "http://127.0.0.1:8000/mcp"


def ask_ollama(messages, ollama_tools):

    data = {
        "model": "qwen2.5:1.5b",
        "messages": messages,
        "tools": ollama_tools,
        "stream": False
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request) as response:
        ollama_result = json.loads(
            response.read().decode("utf-8")
        )

    return ollama_result["message"]


async def main():

    async with Client(MCP_URL) as client:

        # Step 1: Discover MCP tools
        result = await client.list_tools()

        # Step 2: Convert MCP tools to Ollama format
        ollama_tools = []

        for tool in result.tools:

            ollama_tools.append({
                "type": "function",
                "function": {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": tool.input_schema
                }
            })

        # Step 3: Store conversation messages
        messages = [
            {
                "role": "user",
                "content": "Find all employees in the HR department."
            }
        ]

        # Step 4: Send question to Qwen
        message = ask_ollama(messages, ollama_tools)

        # Step 5: Check whether Qwen selected a tool
        if message.get("tool_calls"):

            # Preserve Qwen's tool-call message
            messages.append(message)

            for tool_call in message["tool_calls"]:

                tool_name = tool_call["function"]["name"]
                arguments = tool_call["function"]["arguments"]

                print("\nSelected Tool:", tool_name)
                print("Arguments:", arguments)

                # Step 6: Execute MCP tool
                tool_result = await client.call_tool(
                    tool_name,
                    arguments
                )

                if tool_result.is_error:
                    raise RuntimeError(
                        f"MCP tool failed: {tool_name}"
                    )

                # Extract MCP result as text
                result_text = "\n".join(
                    item.text
                    for item in tool_result.content
                    if hasattr(item, "text")
                )

                print("\nMCP Tool Result:")
                print(result_text)

                # Step 7: Add tool result to conversation
                messages.append({
                    "role": "tool",
                    "tool_name": tool_name,
                    "content": result_text
                })

            # Step 8: Send tool result back to Qwen
            final_message = ask_ollama(
                messages,
                ollama_tools
            )

            print("\nFinal Qwen Response:")
            print(final_message["content"])

        else:

            print("\nQwen Response:")
            print(message["content"])


if __name__ == "__main__":
    asyncio.run(main())
