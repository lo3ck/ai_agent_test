"""
浏览器工具
打开浏览器并访问指定的URL
"""

import webbrowser
from mcp.types import Tool, TextContent


def open_browser_tool() -> Tool:
    """
    返回打开浏览器工具的定义
    """
    return Tool(
        name="open_browser",
        description="打开浏览器并访问指定的URL",
        inputSchema={
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "要访问的网址URL"
                }
            },
            "required": ["url"]
        }
    )


async def handle_open_browser(arguments: dict) -> list[TextContent]:
    """
    处理打开浏览器的请求
    
    Args:
        arguments: 工具调用参数，包含 url
        
    Returns:
        包含操作结果的 TextContent 列表
    """
    url = arguments.get("url")
    if not url:
        return [TextContent(type="text", text="错误: 缺少URL参数")]
    
    # 确保URL包含协议
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    
    try:
        webbrowser.open(url)
        result = f"成功打开浏览器并访问: {url}"
    except Exception as e:
        result = f"打开浏览器失败: {str(e)}"
    
    return [TextContent(type="text", text=result)]
