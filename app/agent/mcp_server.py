"""
MCP Server - 提供系统信息查询工具
使用 SSE (Server-Sent Events) 协议通过 HTTP 提供服务
"""

import asyncio
import json
from typing import Any
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import Response
from mcp.types import Tool, TextContent
import uvicorn

# 导入工具模块
from tools import (
    get_cpu_info_tool,
    handle_cpu_info,
    open_browser_tool,
    handle_open_browser,
    get_browser_automation_tool,
    handle_browser_search,
    get_close_browser_tool,
    close_browser,
    get_jd_login_tool,
    jd_login_and_save
)


# 创建 MCP 服务器实例
mcp_server = Server("system-info-server")

# 工具注册表
TOOL_HANDLERS = {
    "get_cpu_info": handle_cpu_info,
    "open_browser": handle_open_browser,
    "browser_search": handle_browser_search,
    "close_browser": close_browser,
    "jd_login": jd_login_and_save
}


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """
    列出所有可用的工具
    """
    return [
        get_cpu_info_tool(),
        open_browser_tool(),
        get_browser_automation_tool(),
        get_jd_login_tool(),
        get_close_browser_tool()
    ]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """
    执行工具调用
    """
    handler = TOOL_HANDLERS.get(name)
    if handler:
        return await handler(arguments)
    else:
        raise ValueError(f"未知工具: {name}")


async def handle_sse(request):
    """
    处理 SSE 连接
    """
    async with SseServerTransport("/messages") as transport:
        await mcp_server.run(
            transport.read_stream,
            transport.write_stream,
            mcp_server.create_initialization_options()
        )
    return Response()


async def handle_messages(request):
    """
    处理消息端点 - JSON-RPC 请求
    """
    try:
        # 解析请求体
        body = await request.json()
        method = body.get("method")
        params = body.get("params", {})
        request_id = body.get("id")
        
        # 处理不同的方法
        if method == "initialize":
            result = {
                "protocolVersion": "0.1.0",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "system-info-server",
                    "version": "1.0.0"
                }
            }
            return Response(
                content=json.dumps({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": result
                }),
                media_type="application/json"
            )
        
        elif method == "tools/list":
            tools = await list_tools()
            return Response(
                content=json.dumps({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "tools": [
                            {
                                "name": t.name,
                                "description": t.description,
                                "inputSchema": t.inputSchema
                            } for t in tools
                        ]
                    }
                }),
                media_type="application/json"
            )
        
        elif method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            # 调用工具
            result = await call_tool(tool_name, arguments)
            
            return Response(
                content=json.dumps({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": {
                        "content": [
                            {"type": c.type, "text": c.text} for c in result
                        ]
                    }
                }),
                media_type="application/json"
            )
        
        else:
            return Response(
                content=json.dumps({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Method not found: {method}"
                    }
                }),
                media_type="application/json",
                status_code=404
            )
    
    except Exception as e:
        return Response(
            content=json.dumps({
                "jsonrpc": "2.0",
                "id": body.get("id") if 'body' in locals() else None,
                "error": {
                    "code": -32603,
                    "message": f"Internal error: {str(e)}"
                }
            }),
            media_type="application/json",
            status_code=500
        )


# 创建 Starlette 应用
app = Starlette(
    debug=True,
    routes=[
        Route("/sse", endpoint=handle_sse),
        Route("/messages", endpoint=handle_messages, methods=["POST"]),
    ]
)


def main():
    """
    启动 SSE MCP 服务器
    """
    print("启动 MCP SSE 服务器在 http://localhost:8000")
    print("SSE 端点: http://localhost:8000/sse")
    print("消息端点: http://localhost:8000/messages")
    
    uvicorn.run(app, host="127.0.0.1", port=8000)


if __name__ == "__main__":
    main()

