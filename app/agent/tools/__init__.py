"""
MCP Server 工具模块
"""

from .cpu_info import get_cpu_info_tool, handle_cpu_info
from .browser import open_browser_tool, handle_open_browser
from .browser_automation import (
    get_browser_automation_tool,
    handle_browser_search,
    get_close_browser_tool,
    close_browser,
    get_jd_login_tool,
    jd_login_and_save
)

__all__ = [
    'get_cpu_info_tool',
    'handle_cpu_info',
    'open_browser_tool',
    'handle_open_browser',
    'get_browser_automation_tool',
    'handle_browser_search',
    'get_close_browser_tool',
    'close_browser',
    'get_jd_login_tool',
    'jd_login_and_save'
]
