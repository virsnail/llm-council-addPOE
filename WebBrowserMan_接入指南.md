# Web-Browser-Man 接入指南

> 本文档用于在 LLM Council Plus 软件升级（`git pull`）后，指导 AI 或开发者快速将 Web-Browser-Man 的搜索/信息获取 API 接入到 LLM Council Plus 中。
>
> **Web-Browser-Man 是一个完全独立的软件项目**，基于 [DrissionPage](https://gitee.com/g1879/DrissionPage) 驱动真实 Mac 浏览器，通过网页操作获取来自 Perplexity Pro、Gemini（Google AI Pro）、Grok 等平台的信息，并以 REST API 形式对外提供服务。

---

## 一、Web-Browser-Man 概述

### 1.1 项目定位

Web-Browser-Man 是一个独立运行在本地 Mac 上的 Python 服务，它：

- 驱动**真实的 Chrome/Edge 浏览器**（非无头浏览器），利用已登录的会员账号
- 通过 DrissionPage 操作网页，输入问题、等待响应、提取答案
- **需要图片识别能力**来处理页面中的非文本内容
- 通过 REST API 对外暴露搜索/问答接口
- 在本地运行，服务地址默认为 `http://localhost:8002`

### 1.2 支持的渠道

| 渠道 | 网址 | 账号类型 | 说明 |
|------|------|---------|------|
| Perplexity | perplexity.ai | Pro 会员 | 高质量搜索+AI问答 |
| Gemini | gemini.google.com | Google AI Pro | Google 最新模型网页版 |
| Grok | grok.com | 免费账号 | xAI 的 Grok 模型网页版 |
| 未来扩展 | - | - | ChatGPT、Claude 等网页版 |

### 1.3 技术要求

- Python 3.11+
- DrissionPage（`pip install drissionpage`）
- FastAPI + Uvicorn（API 服务器）
- 可选：OCR/图片识别库（如 `pytesseract`、`easyocr`、或调用 Vision API）
- Chrome/Edge 浏览器已安装并登录了相关会员账号

---

## 二、Web-Browser-Man 建议的 API 规范

以下是建议的 API 设计，供 Web-Browser-Man 项目实现：

### 2.1 基础信息

```
Base URL: http://localhost:8002
Content-Type: application/json
```

### 2.2 API 端点

#### `GET /health`

健康检查。

**响应：**
```json
{
    "status": "ok",
    "service": "web-browser-man",
    "channels": ["perplexity", "gemini", "grok"],
    "browser_connected": true
}
```

#### `POST /api/search`

核心搜索/问答端点。

**请求：**
```json
{
    "query": "2024年诺贝尔物理学奖得主是谁？",
    "channel": "perplexity",
    "timeout": 60,
    "include_sources": true,
    "include_images": false
}
```

**参数说明：**

| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| `query` | string | 是 | 搜索/问答内容 |
| `channel` | string | 是 | 渠道：`perplexity` / `gemini` / `grok` |
| `timeout` | int | 否 | 超时秒数，默认 60 |
| `include_sources` | bool | 否 | 是否返回来源链接，默认 true |
| `include_images` | bool | 否 | 是否包含图片描述，默认 false |

**响应：**
```json
{
    "success": true,
    "channel": "perplexity",
    "query": "2024年诺贝尔物理学奖得主是谁？",
    "answer": "2024年诺贝尔物理学奖颁发给了 John Hopfield 和 Geoffrey Hinton...",
    "sources": [
        {
            "title": "Nobel Prize in Physics 2024",
            "url": "https://www.nobelprize.org/...",
            "snippet": "The Royal Swedish Academy..."
        }
    ],
    "images": [],
    "elapsed_seconds": 12.5,
    "timestamp": "2026-03-20T10:30:00Z"
}
```

**错误响应：**
```json
{
    "success": false,
    "channel": "perplexity",
    "error": "Browser not connected or page timed out",
    "elapsed_seconds": 60.0
}
```

#### `GET /api/channels`

获取可用渠道列表。

**响应：**
```json
{
    "channels": [
        {
            "id": "perplexity",
            "name": "Perplexity Pro",
            "status": "ready",
            "logged_in": true,
            "last_used": "2026-03-20T10:25:00Z"
        },
        {
            "id": "gemini",
            "name": "Google Gemini",
            "status": "ready",
            "logged_in": true,
            "last_used": null
        },
        {
            "id": "grok",
            "name": "Grok (xAI)",
            "status": "idle",
            "logged_in": true,
            "last_used": null
        }
    ]
}
```

#### `POST /api/test`

测试连接和登录状态。

**请求：**
```json
{
    "channel": "perplexity"
}
```

**响应：**
```json
{
    "success": true,
    "channel": "perplexity",
    "message": "Browser connected and logged in to Perplexity Pro"
}
```

---

## 三、LLM Council Plus 接入方案

### 3.1 接入策略

Web-Browser-Man 作为一个**新的搜索 Provider** 接入 LLM Council Plus 的 `search.py` 模块。这与现有的 DuckDuckGo、Tavily、Brave、Serper 搜索提供商是同级别的。

**核心原则：最小化修改，独立文件优先。**

### 3.2 涉及的文件

| 文件 | 操作类型 | 说明 |
|------|---------|------|
| `backend/providers/web_browser_man.py` | **新增** | Web-Browser-Man 客户端封装 |
| `backend/search.py` | 修改 | 添加 `SearchProvider.WEB_BROWSER_MAN` 枚举值和搜索逻辑 |
| `backend/settings.py` | 修改 | 添加 `web_browser_man_url` 和 `web_browser_man_channel` 配置字段 |
| `backend/main.py` | 修改 | 添加测试端点和 settings 返回字段 |
| `frontend/src/api.js` | 修改 | 添加 `testWebBrowserMan` 方法 |
| `frontend/src/components/settings/SearchSettings.jsx` | 修改 | 添加 Web-Browser-Man 配置 UI |
| `frontend/src/components/Settings.jsx` | 修改 | 添加 Web-Browser-Man 状态和处理函数 |

---

## 四、详细修改说明

### 4.1 新增文件：`backend/providers/web_browser_man.py`

```python
"""Web-Browser-Man client for browser-based search via real web browsers."""

import httpx
from typing import Dict, Any, Optional


class WebBrowserManClient:
    """Client for the Web-Browser-Man local service.
    
    Web-Browser-Man drives a real browser to access:
    - Perplexity Pro (AI-powered search)
    - Google Gemini (AI chat)
    - Grok (xAI chat)
    """

    def __init__(self, base_url: str = "http://localhost:8002"):
        self.base_url = base_url.rstrip("/")

    async def health_check(self) -> Dict[str, Any]:
        """Check if Web-Browser-Man is running and browser is connected."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/health")
                if response.status_code == 200:
                    return response.json()
                return {"status": "error", "message": f"HTTP {response.status_code}"}
        except httpx.ConnectError:
            return {"status": "error", "message": "Cannot connect to Web-Browser-Man"}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    async def search(
        self,
        query: str,
        channel: str = "perplexity",
        timeout: int = 60,
        include_sources: bool = True
    ) -> Dict[str, Any]:
        """Perform a search/query via the specified channel."""
        try:
            async with httpx.AsyncClient(timeout=float(timeout + 10)) as client:
                response = await client.post(
                    f"{self.base_url}/api/search",
                    json={
                        "query": query,
                        "channel": channel,
                        "timeout": timeout,
                        "include_sources": include_sources
                    }
                )
                if response.status_code == 200:
                    return response.json()
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text[:200]}"
                }
        except httpx.TimeoutException:
            return {"success": False, "error": "Request timed out"}
        except httpx.ConnectError:
            return {"success": False, "error": "Cannot connect to Web-Browser-Man"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def get_channels(self) -> list:
        """Get list of available channels."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/channels")
                if response.status_code == 200:
                    data = response.json()
                    return data.get("channels", [])
                return []
        except Exception:
            return []

    async def test_channel(self, channel: str) -> Dict[str, Any]:
        """Test a specific channel's availability."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/test",
                    json={"channel": channel}
                )
                if response.status_code == 200:
                    return response.json()
                return {"success": False, "message": f"HTTP {response.status_code}"}
        except httpx.ConnectError:
            return {"success": False, "message": "Cannot connect to Web-Browser-Man"}
        except Exception as e:
            return {"success": False, "message": str(e)}

    def format_as_search_context(self, result: Dict[str, Any]) -> str:
        """Convert Web-Browser-Man response to search context string
        compatible with LLM Council Plus's search_context format."""
        if not result.get("success"):
            return ""

        parts = []
        answer = result.get("answer", "")
        channel = result.get("channel", "unknown")
        
        parts.append(f"[Source: {channel.title()} via Web-Browser-Man]")
        parts.append("")
        
        if answer:
            parts.append(answer)
            parts.append("")

        sources = result.get("sources", [])
        if sources:
            parts.append("References:")
            for i, source in enumerate(sources, 1):
                title = source.get("title", "")
                url = source.get("url", "")
                snippet = source.get("snippet", "")
                parts.append(f"{i}. {title}")
                if url:
                    parts.append(f"   URL: {url}")
                if snippet:
                    parts.append(f"   {snippet}")
                parts.append("")

        return "\n".join(parts)
```

### 4.2 修改 `backend/search.py`

**修改位置 1**：在 `SearchProvider` 枚举中添加：

```python
WEB_BROWSER_MAN = "web_browser_man"
```

> **搜索关键字**：`class SearchProvider`

**修改位置 2**：在 `perform_web_search` 函数中，现有 provider 分支之后添加：

```python
elif provider == SearchProvider.WEB_BROWSER_MAN:
    results_text = await _search_web_browser_man(
        search_query, max_results
    )
```

> **搜索关键字**：`elif provider == SearchProvider.`（找到最后一个 elif 分支）

**修改位置 3**：添加搜索函数：

```python
async def _search_web_browser_man(query: str, max_results: int = 5) -> str:
    """Search using Web-Browser-Man local service."""
    from .settings import get_settings
    from .providers.web_browser_man import WebBrowserManClient
    
    settings = get_settings()
    base_url = settings.web_browser_man_url or "http://localhost:8002"
    channel = settings.web_browser_man_channel or "perplexity"
    
    client = WebBrowserManClient(base_url)
    result = await client.search(
        query=query,
        channel=channel,
        timeout=60,
        include_sources=True
    )
    
    return client.format_as_search_context(result)
```

### 4.3 修改 `backend/settings.py`

**修改位置**：在 `Settings` 类中添加两个字段（在 `ollama_base_url` 附近）：

```python
# Web-Browser-Man Settings
web_browser_man_url: str = "http://localhost:8002"
web_browser_man_channel: str = "perplexity"  # Default channel: perplexity, gemini, grok
```

> **搜索关键字**：`ollama_base_url`

### 4.4 修改 `backend/main.py`

**修改位置 1**：在 `UpdateSettingsRequest` 类中添加：

```python
web_browser_man_url: Optional[str] = None
web_browser_man_channel: Optional[str] = None
```

**修改位置 2**：在 `get_app_settings()` 返回值中添加：

```python
"web_browser_man_url": settings.web_browser_man_url,
"web_browser_man_channel": settings.web_browser_man_channel,
```

**修改位置 3**：在 `update_app_settings()` 中添加处理逻辑：

```python
if request.web_browser_man_url is not None:
    updates["web_browser_man_url"] = request.web_browser_man_url
if request.web_browser_man_channel is not None:
    updates["web_browser_man_channel"] = request.web_browser_man_channel
```

**修改位置 4**：添加测试端点：

```python
class TestWebBrowserManRequest(BaseModel):
    """Request to test Web-Browser-Man connection."""
    url: str = "http://localhost:8002"
    channel: Optional[str] = None


@app.post("/api/settings/test-web-browser-man")
async def test_web_browser_man(request: TestWebBrowserManRequest):
    """Test Web-Browser-Man service connection."""
    from .providers.web_browser_man import WebBrowserManClient
    
    client = WebBrowserManClient(request.url)
    health = await client.health_check()
    
    if health.get("status") == "ok":
        channels = health.get("channels", [])
        msg = f"Connected! Available channels: {', '.join(channels)}"
        
        # Test specific channel if provided
        if request.channel:
            ch_result = await client.test_channel(request.channel)
            if ch_result.get("success"):
                msg += f"\n{request.channel}: {ch_result.get('message', 'OK')}"
            else:
                msg += f"\n{request.channel}: {ch_result.get('message', 'Failed')}"
        
        return {"success": True, "message": msg}
    else:
        return {"success": False, "message": health.get("message", "Connection failed")}
```

> **搜索关键字**：`test_custom_endpoint` 或 `test_ollama_connection`（在这些端点附近添加）

### 4.5 修改 `frontend/src/api.js`

添加方法：

```javascript
async testWebBrowserMan(url, channel) {
    const response = await fetch(`${API_BASE}/api/settings/test-web-browser-man`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, channel }),
    });
    if (!response.ok) throw new Error('Failed to test Web-Browser-Man');
    return response.json();
},
```

> **搜索关键字**：`testCustomEndpoint` 或 `testOllamaConnection`

### 4.6 修改 `frontend/src/components/settings/SearchSettings.jsx`

在现有搜索提供商列表中添加 Web-Browser-Man 选项：

```jsx
{/* Web-Browser-Man */}
<div className="search-provider-option">
    <label>
        <input
            type="radio"
            name="searchProvider"
            value="web_browser_man"
            checked={selectedSearchProvider === 'web_browser_man'}
            onChange={() => setSelectedSearchProvider('web_browser_man')}
        />
        <span>Web-Browser-Man (Local Browser)</span>
    </label>
    <p className="provider-description">
        Uses your real browser with logged-in accounts (Perplexity Pro, Gemini, Grok)
    </p>
</div>
```

以及 Web-Browser-Man 的配置区域（URL 和 Channel 选择）。

> **搜索关键字**：`search-provider-option` 或 `DuckDuckGo`

### 4.7 修改 `frontend/src/components/Settings.jsx`

添加 Web-Browser-Man 相关状态和处理函数（模式与其他搜索提供商相同）。

---

## 五、数据流

```
用户发送消息 (web_search=true, search_provider=web_browser_man)
    ↓
backend/main.py → event_generator() → perform_web_search()
    ↓
backend/search.py → _search_web_browser_man()
    ↓
backend/providers/web_browser_man.py → WebBrowserManClient.search()
    ↓
HTTP POST http://localhost:8002/api/search
    ↓
Web-Browser-Man 驱动浏览器 → 打开 Perplexity/Gemini/Grok → 输入问题 → 等待回答 → 提取文本
    ↓
返回 JSON 响应 → 格式化为 search_context → 注入 Stage 1 prompt
```

---

## 六、升级后快速重新接入步骤

### 步骤 1：确认独立文件存在

```bash
ls backend/providers/web_browser_man.py
```

如果不存在，根据第 4.1 节重新创建。

### 步骤 2：修改 `backend/search.py`

1. 搜索 `class SearchProvider`，在枚举中添加 `WEB_BROWSER_MAN = "web_browser_man"`
2. 搜索 `perform_web_search` 函数，在 provider 分支中添加 Web-Browser-Man 分支
3. 在文件末尾添加 `_search_web_browser_man` 函数

### 步骤 3：修改 `backend/settings.py`

搜索 `ollama_base_url`，在其附近添加：

```python
web_browser_man_url: str = "http://localhost:8002"
web_browser_man_channel: str = "perplexity"
```

### 步骤 4：修改 `backend/main.py`

1. 搜索 `UpdateSettingsRequest`，添加 `web_browser_man_url` 和 `web_browser_man_channel` 字段
2. 搜索 `get_app_settings`，在返回值中添加这两个字段
3. 搜索 `update_app_settings`，添加处理逻辑
4. 添加 `/api/settings/test-web-browser-man` 端点

### 步骤 5：修改前端

1. `frontend/src/api.js`：添加 `testWebBrowserMan` 方法
2. `frontend/src/components/settings/SearchSettings.jsx`：添加 Web-Browser-Man radio 选项和配置区域
3. `frontend/src/components/Settings.jsx`：添加状态和处理函数

---

## 七、验证清单

- [ ] Web-Browser-Man 服务在 `http://localhost:8002` 运行正常
- [ ] `curl http://localhost:8002/health` 返回 `{"status": "ok"}`
- [ ] 后端启动无报错
- [ ] 前端 Settings → Search Providers 页面显示 Web-Browser-Man 选项
- [ ] 选中 Web-Browser-Man 后可配置 URL 和 Channel
- [ ] 点击 Test 按钮可测试连接
- [ ] 启用 Web Search 后发送消息，正常获取浏览器搜索结果
- [ ] 搜索上下文正确注入到 Stage 1 的提示中

---

## 八、关于 Web-Browser-Man 项目本身的建议

### 8.1 推荐项目结构

```
web-browser-man/
├── main.py                  # FastAPI 入口
├── config.py                # 配置管理
├── requirements.txt         # 依赖
├── channels/
│   ├── base.py              # 渠道基类（抽象）
│   ├── perplexity.py        # Perplexity 操作逻辑
│   ├── gemini.py            # Gemini 操作逻辑
│   ├── grok.py              # Grok 操作逻辑
│   └── __init__.py
├── browser/
│   ├── manager.py           # DrissionPage 浏览器管理
│   ├── ocr.py               # 图片识别模块
│   └── __init__.py
├── models/
│   ├── request.py           # 请求模型
│   └── response.py          # 响应模型
└── README.md
```

### 8.2 渠道基类设计

```python
from abc import ABC, abstractmethod
from DrissionPage import ChromiumPage

class BaseChannel(ABC):
    """所有网页渠道的基类。"""
    
    def __init__(self, page: ChromiumPage):
        self.page = page
    
    @abstractmethod
    async def navigate(self) -> bool:
        """导航到渠道页面并验证登录状态。"""
        pass
    
    @abstractmethod
    async def send_query(self, query: str) -> None:
        """在页面中输入问题。"""
        pass
    
    @abstractmethod
    async def wait_for_response(self, timeout: int = 60) -> bool:
        """等待页面响应完成。"""
        pass
    
    @abstractmethod
    async def extract_answer(self) -> dict:
        """从页面提取答案文本和来源。"""
        pass
    
    @abstractmethod
    async def is_logged_in(self) -> bool:
        """检查是否已登录。"""
        pass
```

### 8.3 图片识别集成

Web-Browser-Man 需要图片识别来处理：
- 页面中的图片/图表内容
- 可能的验证码
- 非文本响应格式

建议方案：
1. **EasyOCR**：`pip install easyocr`，支持多语言
2. **pytesseract**：`pip install pytesseract`，需要系统安装 Tesseract
3. **调用 Vision API**：通过 Poe API 或直接调用 GPT-4V / Gemini Vision 进行图片理解

### 8.4 DrissionPage 核心用法

```python
from DrissionPage import ChromiumPage

page = ChromiumPage()

# 导航
page.get("https://perplexity.ai")

# 等待元素
element = page.ele("css:textarea[placeholder]", timeout=10)

# 输入文本
element.input("你的搜索问题")

# 点击按钮
page.ele("css:button[aria-label='Submit']").click()

# 等待响应出现
page.wait.ele_displayed("css:.prose", timeout=30)

# 提取文本
answer = page.ele("css:.prose").text

# 截图（用于图片识别）
page.get_screenshot(path="screenshot.png")
```

### 8.5 端口和启动

```bash
# Web-Browser-Man 默认端口 8002（避开 LLM Council Plus 的 8001）
cd web-browser-man
pip install -r requirements.txt
python main.py  # 启动在 http://localhost:8002
```

---

## 九、快速 Diff 参考

| 文件 | 搜索关键字 | 操作 |
|------|-----------|------|
| `backend/search.py` | `class SearchProvider` | 添加 `WEB_BROWSER_MAN` 枚举值 |
| `backend/search.py` | `elif provider == SearchProvider.` | 添加 WBM 分支 |
| `backend/search.py` | 文件末尾 | 添加 `_search_web_browser_man` 函数 |
| `backend/settings.py` | `ollama_base_url` | 在其附近添加 WBM 配置字段 |
| `backend/main.py` | `UpdateSettingsRequest` | 添加 WBM URL/Channel 字段 |
| `backend/main.py` | `get_app_settings` | 添加 WBM 返回字段 |
| `backend/main.py` | `update_app_settings` 处理逻辑 | 添加 WBM 更新逻辑 |
| `backend/main.py` | `test_custom_endpoint` | 在附近添加 WBM 测试端点 |
| `frontend/src/api.js` | `testCustomEndpoint` | 添加 WBM 测试方法 |
| `frontend/src/components/settings/SearchSettings.jsx` | `search-provider-option` | 添加 WBM radio 和配置 |
| `frontend/src/components/Settings.jsx` | 搜索相关状态 | 添加 WBM 状态和处理 |

---

## 十、注意事项

1. **浏览器必须保持打开**：Web-Browser-Man 操作的是真实浏览器，用户的 Chrome/Edge 需要运行
2. **登录状态需要手动维护**：如果会员过期或需要重新登录，用户需要手动在浏览器中处理
3. **并发限制**：同一浏览器标签页一次只能处理一个查询，需要排队或使用多标签
4. **响应时间较长**：浏览器操作比 API 慢（通常 10-60 秒），需要在 UI 中有明确的等待提示
5. **不影响现有搜索功能**：Web-Browser-Man 只是一个额外的搜索提供商选项，不替代现有 API 搜索
