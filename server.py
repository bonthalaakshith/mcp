from mcp.server import MCPServer

mcp = MCPServer("Employee Management Server")

@mcp.tool()
async def get_employees():
    """Fetch all employee names."""
    return ["Akash", "Rahul", "John"]


@mcp.tool()
async def get_employee(employee_id: int) -> dict:
    """Fetch employee details using employee ID."""

    return {
        "id": employee_id,
        "name": "Akash",
        "department": "IT"
    }


@mcp.tool()
async def search_employees(department: str):
    """Search employees by department name."""

    employees = [
        {"id": 101, "name": "Akash", "department": "IT"},
        {"id": 102, "name": "Rahul", "department": "HR"},
        {"id": 103, "name": "John", "department": "IT"}
    ]

    return [
        employee for employee in employees
        if employee["department"].lower() == department.lower()
    ]
if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)