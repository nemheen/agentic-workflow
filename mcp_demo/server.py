import sqlite3

from mcp.server.mcpserver import MCPServer

DB_PATH = "features.db"
conn = sqlite3.connect(DB_PATH)

mcp = MCPServer("feature-store")

@mcp.tool()

def list_tables() -> list[str]:
    """List all tables in the database."""
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    return tables

if __name__ == "__main__":
    mcp.run()