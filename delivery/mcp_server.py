"""Server MCP per il tracciamento di transazioni crypto."""

from mcp.server.fastmcp import FastMCP

from delivery.tools.portfolio_tools import register_tools as register_portfolio_tools
from delivery.tools.transaction_tools import register_tools as register_transaction_tools

mcp = FastMCP("crypto-transactions-mcp")

register_transaction_tools(mcp)
register_portfolio_tools(mcp)
