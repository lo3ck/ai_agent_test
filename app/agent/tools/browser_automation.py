"""
浏览器自动化工具
使用 Selenium 控制浏览器进行搜索等操作
"""

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.chrome.service import Service
from mcp.types import Tool, TextContent
import time
import json
import os
from pathlib import Path

try:
    from webdriver_manager.chrome import ChromeDriverManager
    USE_WEBDRIVER_MANAGER = True
except ImportError:
    USE_WEBDRIVER_MANAGER = False


# 全局浏览器实例
_browser_instance = None

# Cookie 存储路径
COOKIE_DIR = Path(__file__).parent.parent / "common"
JD_COOKIE_FILE = COOKIE_DIR / "jd_cookies.json"


def save_jd_cookies(driver):
    """
    保存京东的Cookie到文件
    """
    try:
        cookies = driver.get_cookies()
        COOKIE_DIR.mkdir(exist_ok=True)
        with open(JD_COOKIE_FILE, 'w') as f:
            json.dump(cookies, f)
        print(f"京东Cookie已保存到: {JD_COOKIE_FILE}")
    except Exception as e:
        print(f"保存Cookie失败: {e}")


def load_jd_cookies(driver):
    """
    从文件加载京东的Cookie
    """
    try:
        if JD_COOKIE_FILE.exists():
            with open(JD_COOKIE_FILE, 'r') as f:
                cookies = json.load(f)
            for cookie in cookies:
                # 移除可能导致问题的字段
                cookie.pop('sameSite', None)
                cookie.pop('expiry', None)
                try:
                    driver.add_cookie(cookie)
                except:
                    pass
            print("京东Cookie加载成功")
            return True
    except Exception as e:
        print(f"加载Cookie失败: {e}")
    return False


def get_browser_automation_tool() -> Tool:
    """
    返回浏览器自动化工具的定义
    """
    return Tool(
        name="browser_search",
        description="在已打开的网页中查找搜索框并输入关键词进行搜索",
        inputSchema={
            "type": "object",
            "properties": {
                "url": {
                    "type": "string",
                    "description": "要访问的网站URL"
                },
                "search_text": {
                    "type": "string",
                    "description": "要搜索的关键词"
                }
            },
            "required": ["url", "search_text"]
        }
    )


async def handle_browser_search(arguments: dict) -> list[TextContent]:
    """
    处理浏览器搜索请求
    
    Args:
        arguments: 包含 url 和 search_text
        
    Returns:
        操作结果
    """
    global _browser_instance
    
    url = arguments.get("url")
    search_text = arguments.get("search_text")
    
    if not url or not search_text:
        return [TextContent(type="text", text="错误: 缺少必要参数 (url 或 search_text)")]
    
    # 确保URL包含协议
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    
    try:
        # 初始化浏览器（如果还没有）
        if _browser_instance is None:
            # 配置 Chrome 选项
            from selenium.webdriver.chrome.options import Options
            chrome_options = Options()
            
            # 使用本地 Chrome 的用户数据目录（保留登录状态）
            # macOS Chrome 用户数据目录
            user_data_dir = os.path.expanduser("~/Library/Application Support/Google/Chrome")
            chrome_options.add_argument(f'--user-data-dir={user_data_dir}')
            chrome_options.add_argument('--profile-directory=Default')  # 使用默认配置文件
            
            # chrome_options.add_argument('--headless')  # 无头模式，如需要可取消注释
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            try:
                if USE_WEBDRIVER_MANAGER:
                    # 使用 webdriver-manager 自动管理驱动
                    service = Service(ChromeDriverManager().install())
                    _browser_instance = webdriver.Chrome(service=service, options=chrome_options)
                else:
                    # 使用系统安装的 ChromeDriver
                    _browser_instance = webdriver.Chrome(options=chrome_options)
            except Exception as e:
                error_msg = f"初始化浏览器失败: {str(e)}\n"
                error_msg += "请尝试以下解决方案:\n"
                error_msg += "1. 安装 webdriver-manager: pip3 install webdriver-manager\n"
                error_msg += "2. 或手动安装 ChromeDriver: brew install chromedriver\n"
                error_msg += "3. 确保 Chrome 浏览器已安装"
                return [TextContent(type="text", text=error_msg)]
        
        driver = _browser_instance
        
        # 访问网站
        driver.get(url)
        time.sleep(3)  # 等待页面加载
        
        # 尝试多种常见的搜索框选择器
        search_selectors = [
            (By.ID, "key"),  # 京东搜索框
            (By.NAME, "q"),
            (By.NAME, "search"),
            (By.ID, "search"),
            (By.CLASS_NAME, "search-input"),
            (By.CSS_SELECTOR, "input[type='search']"),
            (By.CSS_SELECTOR, "input[placeholder*='搜索']"),
            (By.CSS_SELECTOR, "input[placeholder*='search']"),
            (By.XPATH, "//input[@type='text' and contains(@placeholder, '搜索')]")
        ]
        
        search_box = None
        for by, selector in search_selectors:
            try:
                search_box = WebDriverWait(driver, 3).until(
                    EC.presence_of_element_located((by, selector))
                )
                if search_box:
                    break
            except TimeoutException:
                continue
        
        if not search_box:
            return [TextContent(type="text", text=f"错误: 在 {url} 上找不到搜索框")]
        
        # 清空搜索框并输入文本
        search_box.clear()
        search_box.send_keys(search_text)
        time.sleep(0.5)
        
        # 提交搜索（尝试多种方式）
        try:
            # 方式1: 按回车键
            search_box.send_keys(Keys.RETURN)
        except:
            try:
                # 方式2: 查找并点击搜索按钮
                search_button = driver.find_element(By.CSS_SELECTOR, "button[type='submit'], .search-button, .search-btn")
                search_button.click()
            except:
                pass
        
        time.sleep(2)  # 等待搜索结果加载
        
        result = f"""成功完成搜索操作:
- 访问网站: {url}
- 搜索关键词: {search_text}
- 当前页面标题: {driver.title}
- 当前URL: {driver.current_url}"""
        
        return [TextContent(type="text", text=result)]
        
    except Exception as e:
        return [TextContent(type="text", text=f"浏览器自动化错误: {str(e)}")]


async def jd_login_and_save(arguments: dict) -> list[TextContent]:
    """
    打开京东登录页面，等待用户手动登录后保存Cookie
    """
    global _browser_instance
    
    try:
        # 初始化浏览器
        if _browser_instance is None:
            from selenium.webdriver.chrome.options import Options
            chrome_options = Options()
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            if USE_WEBDRIVER_MANAGER:
                service = Service(ChromeDriverManager().install())
                _browser_instance = webdriver.Chrome(service=service, options=chrome_options)
            else:
                _browser_instance = webdriver.Chrome(options=chrome_options)
        
        driver = _browser_instance
        
        # 访问京东首页
        driver.get("https://www.jd.com")
        time.sleep(2)
        
        result = """请在浏览器中手动完成以下操作：
1. 点击页面右上角的"你好，请登录"
2. 完成登录（扫码或账号密码）
3. 登录成功后，程序会自动保存Cookie
4. 等待30秒让您完成登录..."""
        
        # 等待用户登录
        time.sleep(30)
        
        # 保存Cookie
        save_jd_cookies(driver)
        
        return [TextContent(type="text", text="京东登录Cookie已保存！后续访问将自动登录。")]
        
    except Exception as e:
        return [TextContent(type="text", text=f"保存登录信息失败: {str(e)}")]


def get_jd_login_tool() -> Tool:
    """
    返回京东登录工具的定义
    """
    return Tool(
        name="jd_login",
        description="打开京东并等待用户手动登录，然后保存登录Cookie供后续使用",
        inputSchema={
            "type": "object",
            "properties": {},
            "required": []
        }
    )


async def close_browser(arguments: dict) -> list[TextContent]:
    """
    关闭浏览器
    """
    global _browser_instance
    
    if _browser_instance:
        try:
            _browser_instance.quit()
            _browser_instance = None
            return [TextContent(type="text", text="浏览器已关闭")]
        except Exception as e:
            return [TextContent(type="text", text=f"关闭浏览器失败: {str(e)}")]
    else:
        return [TextContent(type="text", text="没有打开的浏览器")]


def get_close_browser_tool() -> Tool:
    """
    返回关闭浏览器工具的定义
    """
    return Tool(
        name="close_browser",
        description="关闭自动化浏览器实例",
        inputSchema={
            "type": "object",
            "properties": {},
            "required": []
        }
    )
