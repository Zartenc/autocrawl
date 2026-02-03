import asyncio
import io
import logging
import sys
from pathlib import Path

# Windows 编码修复：强制使用 UTF-8
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from backend.schemas.crawl import CrawlRequest, CrawlResponse
from backend.services.crawler import crawl_and_extract
from backend.services.exporter import EXPORT_DIR, export_to_excel

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="AutoCrawl", description="自动化网页采集系统")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/api/crawl", response_model=CrawlResponse)
async def crawl(req: CrawlRequest):
    """执行采集任务：接收URL和字段定义，返回结构化数据和Excel下载链接"""

    if not req.fields:
        raise HTTPException(status_code=400, detail="至少需要定义一个采集字段")

    try:
        data = await crawl_and_extract(str(req.url), req.fields)
    except Exception as e:
        return CrawlResponse(success=False, message=f"采集失败：{e}")

    if not data:
        return CrawlResponse(success=True, message="采集完成，但未提取到数据", data=[])

    # 导出 Excel
    field_names = [f.name for f in req.fields]
    filename = export_to_excel(data, field_names)

    return CrawlResponse(
        success=True,
        message=f"采集完成，共提取 {len(data)} 条数据",
        data=data,
        download_url=f"/api/download/{filename}",
    )


@app.get("/api/download/{filename}")
async def download(filename: str):
    """下载导出的 Excel 文件"""

    filepath = EXPORT_DIR / filename
    if not filepath.exists():
        raise HTTPException(status_code=404, detail="文件不存在")
    return FileResponse(
        str(filepath),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=filename,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
