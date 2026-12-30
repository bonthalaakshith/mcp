from mcp.server import MCPServer

mcp = MCPServer("DevOps Management Server")


@mcp.tool()
async def get_pods():
    """Get Kubernetes pod information."""

    return [
        {"name": "employee-api", "status": "Running"},
        {"name": "database", "status": "Running"}
    ]


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8002
    )