"""
阿里云AI聊天应用
使用LangChain标准接口连接阿里云通义千问模型，通过SSE连接MCP服务器获取系统信息
"""

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
import json
import asyncio
import httpx
from pathlib import Path


def load_api_key():
    """
    从JSON配置文件加载API密钥
    """
    # 获取当前文件所在目录
    current_dir = Path(__file__).parent.parent
    # 配置文件路径
    config_file = current_dir / "common" / "config.json"
    
    try:
        with open(config_file, "r", encoding="utf-8") as f:
            config = json.load(f)
            api_key = config.get("dashscope_api_key")
            if not api_key:
                raise ValueError("API密钥为空")
            return api_key
    except FileNotFoundError:
        print(f"错误: 配置文件不存在 {config_file}")
        return None
    except json.JSONDecodeError as e:
        print(f"错误: JSON格式错误 {e}")
        return None
    except Exception as e:
        print(f"错误: 读取配置文件失败 {e}")
        return None


async def get_cpu_info_from_mcp():
    """
    通过HTTP连接MCP SSE服务器获取CPU信息
    """
    mcp_server_url = "http://localhost:8000"
    
    try:
        async with httpx.AsyncClient() as client:
            # 初始化连接
            response = await client.post(
                f"{mcp_server_url}/messages",
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "0.1.0",
                        "clientInfo": {
                            "name": "aliyun-ai-chat",
                            "version": "1.0.0"
                        }
                    }
                },
                timeout=10.0
            )
            
            # 调用工具获取CPU信息
            response = await client.post(
                f"{mcp_server_url}/messages",
                json={
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "get_cpu_info",
                        "arguments": {}
                    }
                },
                timeout=10.0
            )
            
            if response.status_code == 200:
                result = response.json()
                if "result" in result and "content" in result["result"]:
                    content = result["result"]["content"]
                    if len(content) > 0 and "text" in content[0]:
                        return content[0]["text"]
            
            return "无法获取CPU信息"
            
    except httpx.ConnectError:
        return "错误: 无法连接到MCP服务器，请确保服务器已启动 (python3 mcp_server.py)"
    except Exception as e:
        return f"MCP调用错误: {e}"


async def open_browser_from_mcp(url: str):
    """
    通过HTTP连接MCP服务器打开浏览器
    """
    mcp_server_url = "http://localhost:8000"
    
    try:
        async with httpx.AsyncClient() as client:
            # 调用工具打开浏览器
            response = await client.post(
                f"{mcp_server_url}/messages",
                json={
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "open_browser",
                        "arguments": {"url": url}
                    }
                },
                timeout=10.0
            )
            
            if response.status_code == 200:
                result = response.json()
                if "result" in result and "content" in result["result"]:
                    content = result["result"]["content"]
                    if len(content) > 0 and "text" in content[0]:
                        return content[0]["text"]
            
            return "无法打开浏览器"
            
    except httpx.ConnectError:
        return "错误: 无法连接到MCP服务器，请确保服务器已启动 (python3 mcp_server.py)"
    except Exception as e:
        return f"MCP调用错误: {e}"


async def browser_search_from_mcp(url: str, search_text: str):
    """
    通过HTTP连接MCP服务器进行浏览器自动化搜索
    """
    mcp_server_url = "http://localhost:8000"
    
    try:
        async with httpx.AsyncClient() as client:
            # 调用浏览器搜索工具
            response = await client.post(
                f"{mcp_server_url}/messages",
                json={
                    "jsonrpc": "2.0",
                    "id": 4,
                    "method": "tools/call",
                    "params": {
                        "name": "browser_search",
                        "arguments": {
                            "url": url,
                            "search_text": search_text
                        }
                    }
                },
                timeout=30.0  # 浏览器操作需要更长时间
            )
            
            if response.status_code == 200:
                result = response.json()
                if "result" in result and "content" in result["result"]:
                    content = result["result"]["content"]
                    if len(content) > 0 and "text" in content[0]:
                        return content[0]["text"]
            
            return "无法执行浏览器搜索"
            
    except httpx.ConnectError:
        return "错误: 无法连接到MCP服务器，请确保服务器已启动 (python3 mcp_server.py)"
    except Exception as e:
        return f"MCP调用错误: {e}"


async def main_async():
    """
    连接阿里云AI并进行流式对话（异步版本）
    """
    # 从配置文件加载API密钥
    api_key = load_api_key()
    
    if not api_key:
        print("错误: 无法加载API密钥")
        return
    
    # 使用标准的LangChain ChatOpenAI接口，配置阿里云兼容的参数
    chat = ChatOpenAI(
        model="qwen-turbo",
        openai_api_key=api_key,
        openai_api_base="https://dashscope.aliyuncs.com/compatible-mode/v1",
        streaming=True,
        temperature=0.7
    )
    
    # 先通过MCP获取CPU信息
    print("正在获取CPU信息...\n")
    cpu_info = await get_cpu_info_from_mcp()
    print(f"{cpu_info}\n")
    
    # 准备问题，让AI基于获取的信息回答
    question = "根据上面的CPU信息，请告诉我这台电脑的CPU类型是什么？"
    print(f"问题: {question}\n")
    print("回答: ", end="", flush=True)
    
    # 创建消息，包含系统消息和用户问题
    messages = [
        SystemMessage(content=f"以下是系统CPU信息:\n{cpu_info}"),
        HumanMessage(content=question)
    ]
    
    # 流式调用并打印响应
    try:
        for chunk in chat.stream(messages):
            if hasattr(chunk, 'content'):
                print(chunk.content, end="", flush=True)
        print("\n\n")
    except Exception as e:
        print(f"\n错误: {e}")
    
    # 通过MCP使用浏览器自动化访问京东并搜索
    print("=" * 50)
    print("\n正在使用浏览器自动化访问京东并搜索 MacBook Air...\n")
    search_result = await browser_search_from_mcp("www.jd.com", "macbook air")
    print(f"{search_result}\n")
    
    # 让AI分析搜索结果
    question2 = "我已经在京东上搜索了'macbook air'，请根据上面的搜索结果信息，告诉我接下来应该如何查看MacBook Air M4的价格？"
    print(f"问题: {question2}\n")
    print("回答: ", end="", flush=True)
    
    messages2 = [
        SystemMessage(content=f"用户执行了浏览器自动化搜索:\n{search_result}"),
        HumanMessage(content=question2)
    ]
    
    try:
        for chunk in chat.stream(messages2):
            if hasattr(chunk, 'content'):
                print(chunk.content, end="", flush=True)
        print("\n")
    except Exception as e:
        print(f"\n错误: {e}")


def main():
    """
    主函数入口
    """
    asyncio.run(main_async())


if __name__ == "__main__":
    main()
