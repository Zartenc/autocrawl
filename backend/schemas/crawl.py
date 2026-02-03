from pydantic import BaseModel, HttpUrl


class FieldDef(BaseModel):
    """用户定义的采集字段"""

    name: str
    description: str
    example: str = ""


class CrawlRequest(BaseModel):
    """采集请求"""

    url: HttpUrl
    fields: list[FieldDef]


class CrawlResponse(BaseModel):
    """采集响应（预览数据）"""

    success: bool
    message: str
    data: list[dict] = []
    download_url: str = ""
