# AutoCrawl - 自动采集系统

面向非技术用户的自动化网页采集系统。用户只需填写目标URL和描述采集字段，系统自动完成智能采集并返回Excel结果。

## 技术栈

- **前端**：Vue 3 + Vite + Element Plus + TypeScript
- **后端**：Python 3.11+ + FastAPI
- **采集引擎**：crawl4ai (LLMExtractionStrategy)
- **LLM**：支持 OpenAI / 智谱 GLM / DeepSeek 等
- **数据导出**：openpyxl (Excel)

## 快速开始

### 1. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

**智谱 GLM 配置示例：**
```env
OPENAI_API_KEY=your-zhipu-api-key
OPENAI_BASE_URL=https://open.bigmodel.cn/api/paas/v4/
MODEL_NAME=glm-4-plus
```

### 2. 安装 Playwright 浏览器

```bash
playwright install chromium
```

### 3. 启动后端

```bash
cd backend
pip install -r requirements.txt
cd ..
python -m backend.main
```

### 4. 启动前端

```bash
cd frontend
npm install
npm run dev
```

### 5. 使用

访问 http://localhost:5173

1. 输入目标网页 URL
2. 定义要采集的字段（名称、描述、示例值）
3. 点击"开始采集"
4. 查看结果并下载 Excel

## 项目结构

```
autocrawl/
├── backend/                    # 后端服务
│   ├── main.py                # FastAPI 入口
│   ├── config.py              # 配置管理
│   ├── services/
│   │   ├── crawler.py         # 采集服务
│   │   └── exporter.py        # Excel导出
│   └── schemas/
│       └── crawl.py           # 数据模型
├── frontend/                   # 前端应用
│   └── src/
│       ├── App.vue
│       ├── components/
│       │   ├── CrawlForm.vue  # 采集表单
│       │   └── ResultView.vue # 结果展示
│       └── api/
│           └── crawl.ts       # API 封装
├── .env                       # 环境变量（需自行创建）
└── .env.example               # 环境变量示例
```

## 支持的 LLM 服务

| 服务商 | BASE_URL | MODEL_NAME |
|--------|----------|------------|
| OpenAI | 不填 | gpt-4o |
| 硅基流动 | https://api.siliconflow.cn/v1 | Qwen/Qwen2.5-Coder-7B-Instruct |
| 智谱 GLM | https://open.bigmodel.cn/api/paas/v4/ | glm-4-plus |
| DeepSeek | https://api.deepseek.com | deepseek-chat |

## Cloudflare 绕过

系统支持自动检测并绕过 Cloudflare 五秒盾验证：

1. 首先使用 crawl4ai 尝试采集
2. 若检测到 Cloudflare 验证页面，自动切换到 DrissionPage 模式
3. 使用 CDP 点击验证码 + Fetch 发包绕过验证
4. 获取真实页面内容后进行 LLM 提取

## 注意事项

- Windows 系统已做兼容处理
- 确保 API 账户有足够余额
- 复杂网页可能需要等待较长时间
- Cloudflare 绕过需要安装 Chrome 浏览器
