# AutoCrawl - 自动采集系统

面向非技术用户的自动化网页采集系统。用户输入目标URL和字段定义，系统使用 LLM 智能提取数据并导出 Excel。

## 快速命令

### 后端启动
```bash
cd backend
pip install -r requirements.txt
cd ..
python -m backend.main
```
后端服务运行在 http://localhost:8000

### 前端启动
```bash
cd frontend
npm install
npm run dev
```
前端服务运行在 http://localhost:5173

### 首次运行前
```bash
# 安装 Playwright 浏览器（采集引擎依赖）
playwright install chromium

# 复制并配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Key
```

## 技术架构

```
┌─────────────────────────────────────────────────────────┐
│                    前端 (Vue 3 + Element Plus)           │
│  - 采集表单：URL + 动态字段定义                          │
│  - 结果展示：数据表格 + Excel 下载                       │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP API (axios)
┌────────────────────────▼────────────────────────────────┐
│                  后端 (FastAPI + Python 3.11+)           │
│  ┌─────────────────────────────────────────────────┐   │
│  │  crawler.py - 采集服务                           │   │
│  │  - crawl4ai + LLMExtractionStrategy              │   │
│  │  - Cloudflare 绕过 (DrissionPage + CDP)          │   │
│  └─────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────┐   │
│  │  exporter.py - Excel 导出 (openpyxl)             │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## 项目结构

```
autocrawl/
├── backend/
│   ├── main.py              # FastAPI 入口，API 路由
│   ├── config.py            # 配置管理 (pydantic-settings)
│   ├── services/
│   │   ├── crawler.py       # 核心采集逻辑
│   │   ├── cf_bypass.py     # Cloudflare 五秒盾绕过
│   │   └── exporter.py      # Excel 导出
│   ├── schemas/
│   │   └── crawl.py         # Pydantic 请求/响应模型
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.vue          # 主应用组件
│   │   ├── components/
│   │   │   ├── CrawlForm.vue   # 采集表单
│   │   │   └── ResultView.vue  # 结果展示
│   │   └── api/
│   │       └── crawl.ts     # API 调用封装
│   └── package.json
├── .env                     # 环境变量（需自行创建）
└── .env.example             # 环境变量示例
```

## 核心模式与设计决策

### 1. 动态 Schema 构建
用户定义的字段会动态转换为 JSON Schema，供 LLM 提取时使用：
```python
# crawler.py: build_schema()
def build_schema(fields: list[FieldDef]) -> dict:
    # 将用户字段转为 JSON Schema 格式
```

### 2. Windows 兼容性处理
- 使用 `WindowsProactorEventLoopPolicy` 解决 asyncio 问题
- 使用 `ThreadPoolExecutor` 在独立线程运行 Playwright
- UTF-8 编码包装 stdout/stderr 解决中文输出问题

### 3. Cloudflare 绕过策略
1. 首先使用 crawl4ai 尝试采集
2. 检测到 Cloudflare 验证页面时，切换到 DrissionPage
3. 使用 CDP 模拟人类鼠标移动和点击
4. 通过浏览器 Fetch API 获取真实内容

### 4. LLM 提供商抽象
通过 litellm 支持多个 LLM 服务：
- OpenAI (gpt-4o)
- 智谱 GLM (glm-4-plus)
- 硅基流动 (Qwen 系列)
- DeepSeek (deepseek-chat)

## 环境变量

| 变量名 | 说明 | 示例 |
|--------|------|------|
| OPENAI_API_KEY | LLM API 密钥 | sk-xxx |
| OPENAI_BASE_URL | API 基础 URL（可选） | https://api.siliconflow.cn/v1 |
| MODEL_NAME | 模型名称 | gpt-4o, glm-4-plus |
| CF_BYPASS_ENABLED | Cloudflare 绕过开关 | true/false |

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/crawl | 执行采集任务 |
| GET | /api/download/{filename} | 下载 Excel 文件 |

## 注意事项

- Cloudflare 绕过需要安装 Chrome 浏览器
- 复杂网页采集可能需要较长时间
- 确保 LLM API 账户有足够余额
- Excel 导出文件保存在 `backend/exports/` 目录
