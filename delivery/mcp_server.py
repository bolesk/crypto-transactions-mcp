"""Server MCP per il tracciamento di transazioni crypto."""

from mcp.server.fastmcp import FastMCP

from delivery.tools.transaction_tools import register_tools

mcp = FastMCP("crypto-transactions-mcp")

register_tools(mcp)
