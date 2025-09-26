from hyprai.config import ensure_google_api_key, load_env
from hyprai.tools import get_all_tools
from langchain_mcp_adapters.tools import to_fastmcp
from mcp.server.fastmcp import FastMCP

load_env()
ensure_google_api_key(prompt=True)
tools = get_all_tools()
fastmcp_tools = [to_fastmcp(tool) for tool in tools]
mcp = FastMCP("HyprAI Tools", tools=fastmcp_tools)
