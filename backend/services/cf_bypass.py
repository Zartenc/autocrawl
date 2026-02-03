"""
Cloudflare 五秒盾绕过模块
基于 DrissionPage + CDP 点击 + Fetch 发包
"""

import logging
import time
from random import uniform, randint
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# 全局鼠标状态
_mouse_state = {"x": randint(200, 600), "y": randint(200, 600)}


class CloudflareBypass:
    """Cloudflare Turnstile 验证码绕过"""

    def __init__(self, page):
        """
        Args:
            page: DrissionPage 的 ChromiumPage 对象
        """
        self.page = page

    def find_cf_iframe(self) -> Optional[int]:
        """查找 Cloudflare 验证码 iframe 的 nodeId"""
        logger.info("正在扫描 Cloudflare iframe...")
        try:
            result = self.page.run_cdp("DOM.getFlattenedDocument", depth=-1, pierce=True)
            nodes = result.get("nodes", [])

            for node in nodes:
                if node.get("nodeName") == "IFRAME":
                    attrs = dict(
                        zip(node.get("attributes", [])[::2], node.get("attributes", [])[1::2])
                    )
                    src = attrs.get("src", "")
                    title = attrs.get("title", "")
                    if "challenges.cloudflare.com" in src or "Cloudflare" in title:
                        logger.info(f"发现 Cloudflare iframe, NodeId: {node['nodeId']}")
                        return node["nodeId"]
        except Exception as e:
            logger.error(f"扫描 iframe 失败: {e}")
        return None

    def human_move(self, target_x: float, target_y: float):
        """模拟人类鼠标移动轨迹"""
        global _mouse_state
        start_x, start_y = _mouse_state["x"], _mouse_state["y"]
        steps = 20

        for i in range(steps + 1):
            # 缓动函数
            t = 1 - (1 - i / steps) ** 2
            x = start_x + (target_x - start_x) * t
            y = start_y + (target_y - start_y) * t
            self.page.run_cdp(
                "Input.dispatchMouseEvent",
                type="mouseMoved",
                button="left",
                x=x,
                y=y,
                modifiers=0,
            )
            time.sleep(0.01)

        _mouse_state = {"x": target_x, "y": target_y}

    def click_turnstile(self, iframe_node_id: int) -> bool:
        """点击 Turnstile 验证码复选框"""
        try:
            result = self.page.run_cdp("DOM.getBoxModel", nodeId=iframe_node_id)
            box = result.get("model", {}).get("content")
            if not box:
                return False

            iframe_left = box[0]
            iframe_top = box[1]

            # Turnstile 复选框中心点（300x65 规格）
            target_x = iframe_left + 35 + uniform(-2, 2)
            target_y = iframe_top + 32 + uniform(-2, 2)

            # 聚焦并移动鼠标
            self.page.run_cdp("DOM.focus", nodeId=iframe_node_id)
            time.sleep(0.2)
            self.human_move(target_x, target_y)
            time.sleep(0.3)

            # 发送点击事件
            logger.info(f"点击验证码位置: ({target_x:.1f}, {target_y:.1f})")
            self.page.run_cdp(
                "Input.dispatchMouseEvent",
                type="mousePressed",
                button="left",
                x=target_x,
                y=target_y,
                clickCount=1,
            )
            self.page.run_cdp(
                "Input.dispatchMouseEvent",
                type="mouseReleased",
                button="left",
                x=target_x,
                y=target_y,
                clickCount=1,
            )
            return True

        except Exception as e:
            logger.error(f"点击验证码失败: {e}")
            return False

    def wait_for_page_load(self, timeout: int = 30) -> bool:
        """等待页面加载完成（验证通过后的跳转）"""
        logger.info("等待页面加载...")
        start_time = time.time()

        while time.time() - start_time < timeout:
            try:
                # 检查页面是否还是 Cloudflare 验证页面
                html = self.page.html
                if not is_cloudflare_challenge(html):
                    logger.info("页面已加载完成，验证通过")
                    return True
            except Exception as e:
                logger.debug(f"检查页面状态: {e}")

            time.sleep(1)

        return False

    def handle_challenge(self, max_attempts: int = 10, wait_after_click: float = 5) -> bool:
        """
        处理 Cloudflare 验证码挑战

        Args:
            max_attempts: 最大尝试次数
            wait_after_click: 点击后等待时间

        Returns:
            是否成功通过验证
        """
        self.page.run_cdp("DOM.enable")
        self.page.run_cdp("Page.enable")

        for attempt in range(max_attempts):
            logger.info(f"尝试处理 Cloudflare 验证 (第 {attempt + 1} 次)")
            iframe_node_id = self.find_cf_iframe()

            if iframe_node_id:
                if self.click_turnstile(iframe_node_id):
                    logger.info("已点击验证码，等待验证结果...")
                    time.sleep(wait_after_click)

                    # 等待页面跳转/加载
                    if self.wait_for_page_load(timeout=15):
                        logger.info("Cloudflare 验证通过")
                        return True
            else:
                # 没有找到 iframe，可能已经通过验证
                html = self.page.html
                if not is_cloudflare_challenge(html):
                    logger.info("未发现验证码，页面已正常加载")
                    return True

            time.sleep(1)

        return False

    def fetch_with_bypass(self, url: str, method: str = "GET", body: dict = None) -> str:
        """
        使用浏览器 Fetch API 发送请求（绕过验证）

        Args:
            url: 请求 URL
            method: 请求方法
            body: 请求体

        Returns:
            响应内容
        """
        body_str = "null"
        if body:
            import json
            body_str = json.dumps(body)

        expression = f'''
        (async () => {{
            delete window.__fetch_result__;
            try {{
                const response = await fetch("{url}", {{
                    "headers": {{
                        "accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                        "accept-language": "zh-CN,zh;q=0.9,en;q=0.8",
                        "sec-fetch-dest": "document",
                        "sec-fetch-mode": "navigate",
                        "sec-fetch-site": "same-origin",
                    }},
                    "body": {body_str if body else 'null'},
                    "method": "{method}",
                    "mode": "cors",
                    "credentials": "include"
                }});
                const data = await response.text();
                window.__fetch_result__ = data;
                return data;
            }} catch (e) {{
                window.__fetch_result__ = "ERROR: " + e.message;
                return window.__fetch_result__;
            }}
        }})()
        '''

        self.page.run_cdp("Runtime.evaluate", expression=expression, awaitPromise=True)

        # 获取结果
        result = self.page.run_cdp(
            "Runtime.evaluate",
            expression="window.__fetch_result__",
            awaitPromise=True,
        )

        value = result.get("result", {}).get("value", "")
        return value if value else ""


def is_cloudflare_challenge(html: str) -> bool:
    """检测是否为 Cloudflare 验证页面"""
    if not html:
        return False

    cf_indicators = [
        "challenges.cloudflare.com",
        "cf-turnstile",
        "Just a moment...",
        "Checking your browser",
        "Enable JavaScript and cookies to continue",
        "cf-browser-verification",
        "Attention Required! | Cloudflare",
        "ray-id",
        "_cf_chl_opt",
    ]
    return any(indicator in html for indicator in cf_indicators)
