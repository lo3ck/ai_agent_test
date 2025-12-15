"""
CPU 信息工具
获取本地CPU类型和详细信息
"""

import platform
from mcp.types import Tool, TextContent


def get_cpu_info_tool() -> Tool:
    """
    返回 CPU 信息工具的定义
    """
    return Tool(
        name="get_cpu_info",
        description="获取本地CPU类型和详细信息",
        inputSchema={
            "type": "object",
            "properties": {},
            "required": []
        }
    )


async def handle_cpu_info(arguments: dict) -> list[TextContent]:
    """
    处理获取 CPU 信息的请求
    
    Args:
        arguments: 工具调用参数（此工具不需要参数）
        
    Returns:
        包含 CPU 信息的 TextContent 列表
    """
    # 获取CPU信息
    cpu_info = {
        "processor": platform.processor(),
        "machine": platform.machine(),
        "system": platform.system(),
        "platform": platform.platform(),
        "architecture": platform.architecture()[0]
    }
    
    result = f"""CPU信息:
- 处理器: {cpu_info['processor']}
- 架构: {cpu_info['machine']} ({cpu_info['architecture']})
- 系统: {cpu_info['system']}
- 平台: {cpu_info['platform']}"""
    
    return [TextContent(type="text", text=result)]
