"""
网页采集服务
支持普通采集和 Cloudflare 五秒盾绕过
"""

import asyncio
import json
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Optional, Tuple

from crawl4ai import AsyncWebCrawler, BrowserConfig, CrawlerRunConfig, LLMConfig
from crawl4ai.extraction_strategy import LLMExtractionStrategy

from backend.config import settings
from backend.schemas.crawl import FieldDef
from backend.services.cf_bypass import CloudflareBypass, is_cloudflare_challenge

logger = logging.getLogger(__name__)

# 线程池用于在独立线程中运行采集任务
_executor = ThreadPoolExecutor(max_workers=2)


def build_schema(fields: list[FieldDef]) -> dict:
    """根据用户定义的字段动态构建 JSON Schema"""

    properties = {}
    for field in fields:
        prop: dict = {"type": "string", "description": field.description}
        if field.example:
            prop["examples"] = [field.example]
        properties[field.name] = prop

    return {
        "type": "object",
        "properties": {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": properties,
                    "required": [f.name for f in fields],
                },
                "description": "提取到的所有数据项列表",
            }
        },
        "required": ["items"],
    }


def build_instruction(fields: list[FieldDef]) -> str:
    """构建 LLM 提取指令"""

    lines = ["从网页内容中提取以下字段信息，返回所有匹配的数据项：", ""]
    for f in fields:
        line = f"- **{f.name}**：{f.description}"
        if f.example:
            line += f"（示例：{f.example}）"
        lines.append(line)
    lines.append("")
    lines.append("请尽可能准确地提取所有匹配的数据项。如果页面中有多条数据，全部提取。")
    return "\n".join(lines)


def _fetch_with_drissionpage(url: str) -> Tuple[Optional[str], Optional[str]]:
    """
    使用 DrissionPage 获取页面内容，支持 Cloudflare 绕过

    Returns:
        (html_content, final_url) - 页面 HTML 内容和最终URL，失败返回 (None, None)
    """
    try:
        from DrissionPage import ChromiumPage, ChromiumOptions
    except ImportError:
        logger.warning("DrissionPage 未安装，跳过 Cloudflare 绕过")
        return None, None

    page = None
    try:
        # 配置浏览器
        co = ChromiumOptions()
        co.set_argument("--disable-web-security")
        co.set_argument("--remote-allow-origins", "*")

        page = ChromiumPage(co)
        logger.info("DrissionPage 浏览器已启动")

        # 导航到目标页面
        page.get(url)
        time.sleep(3)

        html = page.html
        current_url = page.url

        # 检测是否有 Cloudflare 验证
        if is_cloudflare_challenge(html):
            logger.info("检测到 Cloudflare 验证，尝试绕过...")
            bypass = CloudflareBypass(page)

            # 尝试处理验证码
            if bypass.handle_challenge():
                logger.info("Cloudflare 验证已通过，获取真实页面内容...")

                # 等待页面完全加载
                time.sleep(2)

                # 获取跳转后的页面内容
                current_url = page.url
                html = page.html

                # 如果当前页面还是验证页面或内容为空，尝试用 fetch 重新获取
                if not html or is_cloudflare_challenge(html) or len(html) < 500:
                    logger.info("使用 Fetch API 重新获取页面内容...")
                    fetched_html = bypass.fetch_with_bypass(url)
                    if fetched_html and len(fetched_html) > len(html or ""):
                        html = fetched_html

                # 最后再检查一次
                if not html or is_cloudflare_challenge(html):
                    # 刷新页面重试
                    logger.info("刷新页面重试...")
                    page.refresh()
                    time.sleep(3)
                    html = page.html
                    current_url = page.url
            else:
                logger.warning("Cloudflare 验证处理失败")
                # 即使验证失败，也尝试获取当前页面内容
                html = page.html
                current_url = page.url

        logger.info(f"获取到页面内容，长度: {len(html) if html else 0}, URL: {current_url}")
        return html, current_url

    except Exception as e:
        logger.error(f"DrissionPage 采集失败: {e}")
        return None, None
    finally:
        if page:
            try:
                page.quit()
            except:
                pass


def _run_crawl_sync(url: str, fields: list[FieldDef]) -> list[dict]:
    """在独立线程中同步运行采集任务"""

    # Windows 下需要在新事件循环中设置正确的策略
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_crawl_async(url, fields))
    finally:
        loop.close()


async def _crawl_async(url: str, fields: list[FieldDef]) -> list[dict]:
    """实际的异步采集逻辑"""

    schema = build_schema(fields)
    instruction = build_instruction(fields)

    logger.info("采集URL: %s", url)
    logger.info("提取指令: %s", instruction)

    # 构建 LLM 配置
    provider = f"openai/{settings.model_name}"
    logger.info("使用模型: %s", provider)

    llm_config = LLMConfig(
        provider=provider,
        api_token=settings.openai_api_key,
        base_url=settings.openai_base_url,
    )

    extraction_strategy = LLMExtractionStrategy(
        llm_config=llm_config,
        schema=schema,
        extraction_type="schema",
        instruction=instruction,
    )

    browser_config = BrowserConfig(headless=True, verbose=False)
    crawl_config = CrawlerRunConfig(extraction_strategy=extraction_strategy, verbose=False)

    html_content = None
    use_drissionpage = False
    result = None

    # 第一次尝试：使用 crawl4ai
    async with AsyncWebCrawler(config=browser_config) as crawler:
        result = await crawler.arun(url=url, config=crawl_config)

        if result.success:
            html_content = result.html
            # 检查是否遇到 Cloudflare（仅当开关启用时）
            if settings.cf_bypass_enabled and html_content and is_cloudflare_challenge(html_content):
                logger.info("检测到 Cloudflare 验证页面，切换到 DrissionPage 模式")
                use_drissionpage = True
        else:
            logger.warning(f"crawl4ai 采集失败: {result.error_message}")
            if settings.cf_bypass_enabled:
                use_drissionpage = True

    # 如果需要，使用 DrissionPage 绕过 Cloudflare
    if use_drissionpage:
        logger.info("使用 DrissionPage 进行 Cloudflare 绕过...")
        html_content, final_url = _fetch_with_drissionpage(url)

        if not html_content:
            raise RuntimeError("采集失败：无法获取页面内容")

        # 仍然是 Cloudflare 页面
        if is_cloudflare_challenge(html_content):
            raise RuntimeError("采集失败：无法绕过 Cloudflare 验证")

        logger.info(f"成功获取页面内容，长度: {len(html_content)}")

        # 使用 LLM 提取 HTML 内容（同步调用）
        return _extract_from_html_sync(html_content, schema, instruction, llm_config)

    # 正常流程：解析 crawl4ai 结果
    if not result or not result.success:
        error_msg = result.error_message if result else "未知错误"
        logger.error("采集失败: %s", error_msg)
        raise RuntimeError(f"采集失败: {error_msg}")

    return _parse_extracted_content(result.extracted_content)


def _extract_from_html_sync(
    html_content: str,
    schema: dict,
    instruction: str,
    llm_config: LLMConfig,
) -> list[dict]:
    """使用 LLM 从 HTML 内容中提取数据（同步版本，避免事件循环关闭问题）"""

    from litellm import completion

    # 构建提取提示
    prompt = f"""请从以下 HTML 内容中提取数据。

提取要求：
{instruction}

输出格式要求：
返回一个 JSON 对象，包含 "items" 数组，数组中每个元素是一条提取的数据。

HTML 内容：
```html
{html_content[:30000]}
```

请直接返回 JSON，不要有其他说明文字。"""

    try:
        # 使用同步版本调用 LLM，避免异步日志任务问题
        response = completion(
            model=llm_config.provider,
            api_key=llm_config.api_token,
            api_base=llm_config.base_url,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )

        content = response.choices[0].message.content
        logger.info(f"LLM 响应: {content[:200]}...")

        # 解析 JSON
        data = json.loads(content)
        if "items" in data:
            return data["items"]
        elif isinstance(data, list):
            return data
        else:
            return [data]

    except Exception as e:
        logger.error(f"LLM 提取失败: {e}")
        raise RuntimeError(f"LLM 提取失败: {e}")


def _parse_extracted_content(extracted) -> list[dict]:
    """解析提取结果"""

    if isinstance(extracted, str):
        extracted = json.loads(extracted)

    # 检查是否有 LLM 错误
    if isinstance(extracted, list) and len(extracted) > 0:
        first_item = extracted[0]
        if isinstance(first_item, dict) and first_item.get("error"):
            error_content = first_item.get("content", "未知错误")
            logger.error("LLM 提取失败: %s", error_content)
            raise RuntimeError(f"LLM 提取失败: {error_content}")

    # 结果可能是列表或包含 items 的对象
    if isinstance(extracted, list):
        if len(extracted) > 0 and isinstance(extracted[0], dict):
            if "items" in extracted[0]:
                return extracted[0]["items"]
            return extracted
    elif isinstance(extracted, dict):
        if "items" in extracted:
            return extracted["items"]
        return [extracted]

    return extracted if isinstance(extracted, list) else [extracted]


async def crawl_and_extract(url: str, fields: list[FieldDef]) -> list[dict]:
    """执行采集和提取，返回结构化数据列表

    支持自动检测并绕过 Cloudflare 五秒盾（可通过 CF_BYPASS_ENABLED 配置）
    """

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(_executor, _run_crawl_sync, url, fields)
