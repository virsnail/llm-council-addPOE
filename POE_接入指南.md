# Poe API 接入指南

> 本文档用于在 LLM Council Plus 软件升级（`git pull`）后，指导 AI 或开发者快速重新接入 Poe API 功能。
> 
> Poe API 提供 OpenAI 兼容的端点 `https://api.poe.com/v1`，使用订阅积分访问数百个 LLM 模型。

---

## 一、架构概述

Poe 作为一个独立的 LLM Provider 接入，遵循本软件的 Provider 抽象架构：

```
用户输入 Poe API Key → Settings 保存 → Council 使用 poe: 前缀路由 → PoeProvider 调用 Poe API
```

**涉及的文件（共 10 个，其中 1 个为新增独立文件）：**

| 文件 | 操作类型 | 说明 |
|------|---------|------|
| `backend/providers/poe.py` | **新增** | Poe Provider 实现（独立文件） |
| `backend/settings.py` | 修改 | 添加 `poe_api_key` 字段和 `enabled_providers` 默认值 |
| `backend/council.py` | 修改 | 导入并注册 PoeProvider |
| `backend/main.py` | 修改 | 添加 API 端点、settings 字段 |
| `frontend/src/api.js` | 修改 | 添加 `testPoeKey` 和 `getPoeModels` 方法 |
| `frontend/src/components/Settings.jsx` | 修改 | 添加 Poe 状态管理和模型加载 |
| `frontend/src/components/settings/ProviderSettings.jsx` | 修改 | 添加 Poe API Key UI |
| `frontend/src/components/settings/CouncilConfig.jsx` | 修改 | 添加 Poe source toggle |
| `frontend/src/components/CouncilGrid.jsx` | 修改 | 添加 Poe 图标和前缀识别 |
| `frontend/src/utils/modelHelpers.js` | 修改 | 添加 `poe:` 前缀识别 |
| `frontend/src/assets/icons/poe.svg` | **新增** | Poe 图标文件 |

---

## 二、升级后快速重新接入步骤

### 前提条件

- 已执行 `git pull` 更新了 LLM Council Plus
- 原始 Poe 相关文件 `backend/providers/poe.py` 和 `frontend/src/assets/icons/poe.svg` 不会被上游覆盖（它们是新增文件）

### 步骤概览

1. 确认独立文件是否存在
2. 修改 `backend/settings.py`
3. 修改 `backend/council.py`
4. 修改 `backend/main.py`
5. 修改 `frontend/src/api.js`
6. 修改 `frontend/src/components/Settings.jsx`
7. 修改 `frontend/src/components/settings/ProviderSettings.jsx`
8. 修改 `frontend/src/components/settings/CouncilConfig.jsx`
9. 修改 `frontend/src/components/CouncilGrid.jsx`
10. 修改 `frontend/src/utils/modelHelpers.js`

---

## 三、详细修改说明

### 3.1 确认独立文件存在

检查以下文件是否在 `git pull` 后仍然存在（它们不属于上游仓库，正常情况下不会被删除）：

- `backend/providers/poe.py`
- `frontend/src/assets/icons/poe.svg`

如果被删除，需要重新创建（内容见附录 A）。

### 3.2 修改 `backend/settings.py`

**修改位置 1**：在 `Settings` 类的 API Keys 区域，`groq_api_key` 之后添加：

```python
poe_api_key: Optional[str] = None
```

**修改位置 2**：在 `DEFAULT_ENABLED_PROVIDERS` 字典中添加：

```python
"poe": False      # Poe API (OpenAI-compatible, subscription-based)
```

> **定位方法**：搜索 `groq_api_key` 和 `DEFAULT_ENABLED_PROVIDERS`

### 3.3 修改 `backend/council.py`

**修改位置 1**：在文件顶部 import 区域添加：

```python
from .providers.poe import PoeProvider
```

**修改位置 2**：在 `PROVIDERS` 字典中添加：

```python
"poe": PoeProvider(),
```

> **定位方法**：搜索 `PROVIDERS = {` 和 `from .providers.custom_openai`

### 3.4 修改 `backend/main.py`

**修改位置 1**：在 `UpdateSettingsRequest` 类中，`groq_api_key` 之后添加：

```python
poe_api_key: Optional[str] = None
```

**修改位置 2**：在 `get_app_settings()` 返回值中，`groq_api_key_set` 之后添加：

```python
"poe_api_key_set": bool(settings.poe_api_key),
```

**修改位置 3**：在 `update_app_settings()` 返回值中，同样添加 `poe_api_key_set`。

**修改位置 4**：在 `update_app_settings()` 函数体中，`groq_api_key` 处理之后添加：

```python
if request.poe_api_key is not None:
    updates["poe_api_key"] = request.poe_api_key
```

**修改位置 5**：添加两个新端点（可放在 `get_custom_endpoint_models` 之后）：

```python
@app.get("/api/poe/models")
async def get_poe_models():
    """Fetch available models from Poe API."""
    from .providers.poe import PoeProvider
    provider = PoeProvider()
    models = await provider.get_models()
    return {"models": models}


class TestPoeRequest(BaseModel):
    """Request to test Poe API key."""
    api_key: Optional[str] = None


@app.post("/api/settings/test-poe")
async def test_poe_api(request: TestPoeRequest):
    """Test Poe API key."""
    from .providers.poe import PoeProvider
    from .settings import get_settings

    api_key = request.api_key
    if not api_key:
        settings = get_settings()
        api_key = settings.poe_api_key

    if not api_key:
        return {"success": False, "message": "No API key provided or configured"}

    provider = PoeProvider()
    return await provider.validate_key(api_key)
```

> **定位方法**：搜索 `UpdateSettingsRequest`、`get_app_settings`、`update_app_settings`、`get_custom_endpoint_models`

### 3.5 修改 `frontend/src/api.js`

在 `testProviderKey` 或 `testOllamaConnection` 方法之前，添加两个方法：

```javascript
async testPoeKey(apiKey) {
    const response = await fetch(`${API_BASE}/api/settings/test-poe`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ api_key: apiKey }),
    });
    if (!response.ok) throw new Error('Failed to test API key');
    return response.json();
},

async getPoeModels() {
    const response = await fetch(`${API_BASE}/api/poe/models`);
    if (!response.ok) throw new Error('Failed to get Poe models');
    return response.json();
},
```

> **定位方法**：搜索 `testProviderKey` 或 `getCustomEndpointModels`

### 3.6 修改 `frontend/src/components/Settings.jsx`

**修改位置 1**：在 Groq 状态声明之后添加 Poe 状态：

```javascript
// Poe State
const [poeApiKey, setPoeApiKey] = useState('');
const [poeAvailableModels, setPoeAvailableModels] = useState([]);
const [isTestingPoe, setIsTestingPoe] = useState(false);
const [poeTestResult, setPoeTestResult] = useState(null);
```

**修改位置 2**：在 `enabledProviders` 初始状态中添加 `poe: false`。

**修改位置 3**：在所有 `isRemoteAvailable` 的定义中添加 `|| enabledProviders.poe`（共 2 处）。

**修改位置 4**：添加 `loadPoeModels` 和 `handleTestPoe` 函数：

```javascript
const loadPoeModels = async () => {
    try {
      const data = await api.getPoeModels();
      if (data.models && data.models.length > 0) {
        const sorted = data.models.sort((a, b) => (a.name || '').localeCompare(b.name || ''));
        setPoeAvailableModels(sorted);
      }
    } catch (err) {
      console.warn('Failed to load Poe models:', err);
    }
};

const handleTestPoe = async () => {
    if (!poeApiKey && !settings.poe_api_key_set) {
      setPoeTestResult({ success: false, message: 'Please enter an API key first' });
      return;
    }
    setIsTestingPoe(true);
    setPoeTestResult(null);
    try {
      const keyToTest = poeApiKey || null;
      const result = await api.testPoeKey(keyToTest);
      setPoeTestResult(result);
      if (result.success && poeApiKey) {
        await api.updateSettings({ poe_api_key: poeApiKey });
        setPoeApiKey('');
        await loadSettings();
        setSuccess(true);
        setTimeout(() => setSuccess(false), 3000);
      }
    } catch (err) {
      setPoeTestResult({ success: false, message: 'Test failed' });
    } finally {
      setIsTestingPoe(false);
    }
};
```

**修改位置 5**：在 `loadSettings` 函数中，在 `loadModels()` 之后添加：

```javascript
if (data.poe_api_key_set) {
    loadPoeModels();
}
```

**修改位置 6**：在 `loadSettings` 中 `setGroqApiKey('')` 之后添加 `setPoeApiKey('')`。

**修改位置 7**：在 `allAvailableModels` useMemo 中，在 custom endpoint 之前添加：

```javascript
if (enabledProviders.poe) {
    models.push(...poeAvailableModels);
}
```

并在 useMemo 依赖数组中添加 `poeAvailableModels`。

**修改位置 8**：在 `confirmResetToDefaults` 中所有 `setEnabledProviders` 和 reset object 中添加 `poe: false`。

**修改位置 9**：在 `ProviderSettings` 组件的 props 中传递 Poe 相关 props：

```jsx
// Poe
poeApiKey={poeApiKey}
setPoeApiKey={(val) => { setPoeApiKey(val); setPoeTestResult(null); }}
handleTestPoe={handleTestPoe}
isTestingPoe={isTestingPoe}
poeTestResult={poeTestResult}
```

**修改位置 10**：在 `handleSave` 中，groq_api_key 处理之后添加：

```javascript
if (poeApiKey && !poeApiKey.startsWith('•')) {
    updates.poe_api_key = poeApiKey;
}
```

> **定位方法**：搜索 `groqApiKey`、`enabledProviders`、`allAvailableModels`、`ProviderSettings`

### 3.7 修改 `frontend/src/components/settings/ProviderSettings.jsx`

**修改位置 1**：添加图标 import：

```javascript
import poeIcon from '../../assets/icons/poe.svg';
```

**修改位置 2**：在组件 props 解构中添加 Poe 相关 props：

```javascript
// Poe
poeApiKey,
setPoeApiKey,
handleTestPoe,
isTestingPoe,
poeTestResult,
```

**修改位置 3**：在 Groq 区域之后、Ollama 区域之前添加 Poe API Key UI 表单（模式与 Groq 完全相同，改为 Poe 字段即可）。

> **定位方法**：搜索 `{/* Groq */}` 和 `{/* Ollama */}`

### 3.8 修改 `frontend/src/components/settings/CouncilConfig.jsx`

**修改位置 1**：在 `isSourceConfigured` 函数中添加：

```javascript
case 'poe': return !!settings?.poe_api_key_set;
```

**修改位置 2**：在 Groq toggle 之后、Custom Endpoint Toggle 之前添加 Poe toggle label：

```jsx
<label 
    className={`toggle-wrapper ${!isSourceConfigured('poe') ? 'source-disabled' : ''}`}
    title={!isSourceConfigured('poe') ? 'SOURCE NOT CONFIGURED - Add API key in LLM API Keys' : ''}
>
    <div className="toggle-switch">
        <input
            type="checkbox"
            checked={enabledProviders.poe || false}
            onChange={(e) => setEnabledProviders(prev => ({ ...prev, poe: e.target.checked }))}
            disabled={!isSourceConfigured('poe')}
        />
        <span className="slider"></span>
    </div>
    <span className="toggle-text">Poe (Subscription)</span>
</label>
```

> **定位方法**：搜索 `isSourceConfigured` 和 `Groq (Fast Inference)`

### 3.9 修改 `frontend/src/components/CouncilGrid.jsx`

**修改位置 1**：添加图标 import：

```javascript
import poeLogo from '../assets/icons/poe.svg';
```

**修改位置 2**：在 `PROVIDER_CONFIG` 中添加：

```javascript
poe: { color: '#5B3ADE', label: 'Poe', logo: poeLogo },
```

**修改位置 3**：在 `getProviderInfo` 函数中，在 `custom:` 检查之前添加：

```javascript
if (id.startsWith('poe:')) return PROVIDER_CONFIG.poe;
```

> **定位方法**：搜索 `PROVIDER_CONFIG` 和 `getProviderInfo`

### 3.10 修改 `frontend/src/utils/modelHelpers.js`

在 `getModelVisuals` 函数中，在 Ollama 检查之前添加：

```javascript
// Poe - CHECK FIRST for prefix-based providers
if (id.startsWith('poe:')) {
    return { name: 'Poe', color: '#5B3ADE', short: 'Poe', icon: '⚡' };
}
```

> **定位方法**：搜索 `ollama:` 或 `getModelVisuals`

---

## 四、模型 ID 前缀格式

Poe 模型使用 `poe:` 前缀：

```
poe:GPT-4o          → 通过 Poe API 访问 GPT-4o
poe:Claude-Sonnet-4 → 通过 Poe API 访问 Claude Sonnet 4
poe:Gemini-2.5-Pro  → 通过 Poe API 访问 Gemini 2.5 Pro
poe:DeepSeek-R1     → 通过 Poe API 访问 DeepSeek R1
```

路由逻辑（`council.py:get_provider_for_model()`）通过 `:` 分割前缀自动匹配到 `PROVIDERS["poe"]`。

---

## 五、Poe API 要点

| 项目 | 值 |
|------|-----|
| Base URL | `https://api.poe.com/v1` |
| 认证 | `Authorization: Bearer <api_key>` |
| 模型列表 | `GET /v1/models` |
| Chat Completions | `POST /v1/chat/completions` |
| API Key 获取 | https://poe.com/api/keys |
| 速率限制 | 500 RPM（模型列表），按订阅积分计费 |
| 兼容性 | OpenAI SDK 完全兼容 |

---

## 六、验证清单

接入完成后，按此清单验证：

- [ ] 后端启动无报错（`uv run python -m backend.main`）
- [ ] 前端启动无报错（`cd frontend && npm run dev`）
- [ ] Settings → LLM API Keys 页面显示 Poe API Key 输入框
- [ ] 输入 Poe API Key 后点击 Test 按钮，显示成功信息
- [ ] Settings → Council Config 页面显示 Poe (Subscription) toggle
- [ ] 启用 Poe toggle 后，模型下拉列表中出现 `[Poe]` 标记的模型
- [ ] 选择 Poe 模型作为 Council 成员，发送消息后正常返回响应
- [ ] CouncilGrid 中 Poe 模型显示正确的紫色图标

---

## 附录 A：独立文件完整内容

### `backend/providers/poe.py`

```python
"""Poe API provider implementation (OpenAI-compatible endpoint)."""

import httpx
from typing import List, Dict, Any
from .base import LLMProvider
from ..settings import get_settings


class PoeProvider(LLMProvider):
    """Poe API provider - accesses hundreds of models via a single API key.
    
    Poe provides an OpenAI-compatible API at https://api.poe.com/v1
    Uses subscription points, no per-model API keys needed.
    """

    BASE_URL = "https://api.poe.com/v1"

    def _get_api_key(self) -> str:
        settings = get_settings()
        return settings.poe_api_key or ""

    async def query(self, model_id: str, messages: List[Dict[str, str]], timeout: float = 120.0, temperature: float = 0.7) -> Dict[str, Any]:
        api_key = self._get_api_key()
        if not api_key:
            return {"error": True, "error_message": "Poe API key not configured"}

        model = model_id.removeprefix("poe:")

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.BASE_URL}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": model,
                        "messages": messages,
                        "temperature": temperature,
                        "stream": False
                    }
                )

                if response.status_code == 429:
                    return {
                        "error": True,
                        "error_message": "Poe rate limit reached or subscription points exhausted"
                    }

                if response.status_code != 200:
                    error_text = response.text[:300]
                    return {
                        "error": True,
                        "error_message": f"Poe API error: {response.status_code} - {error_text}"
                    }

                data = response.json()
                content = data["choices"][0]["message"]["content"]
                return {"content": content, "error": False}

        except httpx.TimeoutException:
            return {"error": True, "error_message": "Poe API request timed out"}
        except Exception as e:
            return {"error": True, "error_message": str(e)}

    async def get_models(self) -> List[Dict[str, Any]]:
        api_key = self._get_api_key()
        if not api_key:
            return []

        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )

                if response.status_code != 200:
                    return self._get_fallback_models()

                data = response.json()
                models = []

                excluded_terms = [
                    "embed", "tts", "dall-e", "whisper", "audio",
                    "transcribe", "sora", "image", "video", "music"
                ]

                for model in data.get("data", []):
                    model_id = model.get("id", "")
                    mid_lower = model_id.lower()

                    if any(term in mid_lower for term in excluded_terms):
                        continue

                    arch = model.get("architecture", {})
                    output_mod = arch.get("output_modalities", [])
                    if output_mod and "text" not in output_mod:
                        continue

                    description = model.get("description", "")
                    display_name = model_id

                    models.append({
                        "id": f"poe:{model_id}",
                        "name": f"{display_name} [Poe]",
                        "provider": "Poe",
                        "description": description[:100] if description else "",
                    })

                if models:
                    return sorted(models, key=lambda x: x["name"].lower())

                return self._get_fallback_models()

        except Exception:
            return self._get_fallback_models()

    def _get_fallback_models(self) -> List[Dict[str, Any]]:
        """Known popular models on Poe as fallback."""
        fallback = [
            "GPT-4o", "GPT-4o-Mini", "GPT-5",
            "Claude-Sonnet-4", "Claude-Haiku-4.5",
            "Gemini-2.5-Pro", "Gemini-2.5-Flash",
            "Grok-3", "Grok-3-Mini",
            "DeepSeek-R1", "DeepSeek-V3",
            "Llama-4-Maverick",
        ]
        return [
            {
                "id": f"poe:{name}",
                "name": f"{name} [Poe]",
                "provider": "Poe",
            }
            for name in fallback
        ]

    async def validate_key(self, api_key: str) -> Dict[str, Any]:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.BASE_URL}/models",
                    headers={"Authorization": f"Bearer {api_key}"}
                )

                if response.status_code == 200:
                    data = response.json()
                    model_count = len(data.get("data", []))
                    return {
                        "success": True,
                        "message": f"API key is valid. {model_count} models available."
                    }
                elif response.status_code == 401:
                    return {"success": False, "message": "Invalid API key"}
                else:
                    return {"success": False, "message": f"Poe API error: {response.status_code}"}
        except Exception as e:
            return {"success": False, "message": str(e)}
```

### `frontend/src/assets/icons/poe.svg`

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none">
  <rect width="24" height="24" rx="6" fill="#5B3ADE"/>
  <text x="12" y="16.5" text-anchor="middle" fill="white" font-family="Arial, sans-serif" font-weight="bold" font-size="11">Poe</text>
</svg>
```

---

## 附录 B：快速 Diff 参考

以下是每个文件需要搜索和修改的关键"锚点"字符串：

| 文件 | 搜索关键字 | 操作 |
|------|-----------|------|
| `backend/settings.py` | `groq_api_key` | 在其后添加 `poe_api_key` |
| `backend/settings.py` | `DEFAULT_ENABLED_PROVIDERS` | 添加 `"poe": False` |
| `backend/council.py` | `from .providers.custom_openai` | 在其后添加 Poe import |
| `backend/council.py` | `"custom": CustomOpenAIProvider()` | 在其后添加 `"poe": PoeProvider()` |
| `backend/main.py` | `groq_api_key: Optional` | 在其后添加 `poe_api_key` |
| `backend/main.py` | `groq_api_key_set` | 在其后添加 `poe_api_key_set`（两处） |
| `backend/main.py` | `request.groq_api_key` | 在其后添加 `request.poe_api_key` 处理 |
| `backend/main.py` | `get_openrouter_models` | 在其前添加 Poe 端点 |
| `frontend/src/api.js` | `testProviderKey` 或 `getCustomEndpointModels` | 添加 Poe 方法 |
| `frontend/src/components/Settings.jsx` | `groqTestResult` | 在其后添加 Poe 状态 |
| `frontend/src/components/Settings.jsx` | `enabledProviders` 初始值 | 添加 `poe: false` |
| `frontend/src/components/Settings.jsx` | `isRemoteAvailable` | 添加 `\|\| enabledProviders.poe`（两处） |
| `frontend/src/components/Settings.jsx` | `handleTestOllama` | 在其前添加 `loadPoeModels` 和 `handleTestPoe` |
| `frontend/src/components/Settings.jsx` | `loadModels()` | 在其后添加 Poe 模型加载 |
| `frontend/src/components/Settings.jsx` | `setGroqApiKey('')` | 在其后添加 `setPoeApiKey('')` |
| `frontend/src/components/Settings.jsx` | `customEndpointModels` 在 useMemo | 在其前添加 Poe 模型 |
| `frontend/src/components/Settings.jsx` | `confirmResetToDefaults` | 添加 `poe: false` |
| `frontend/src/components/Settings.jsx` | `ProviderSettings` JSX | 传递 Poe props |
| `frontend/src/components/Settings.jsx` | `groq_api_key` 在 handleSave | 添加 Poe key 保存 |
| `frontend/src/components/settings/ProviderSettings.jsx` | `customEndpointIcon` import | 添加 Poe icon import |
| `frontend/src/components/settings/ProviderSettings.jsx` | `customEndpointName` props | 添加 Poe props |
| `frontend/src/components/settings/ProviderSettings.jsx` | `{/* Ollama */}` | 在其前添加 Poe UI |
| `frontend/src/components/settings/CouncilConfig.jsx` | `case 'custom'` | 在其前添加 `case 'poe'` |
| `frontend/src/components/settings/CouncilConfig.jsx` | `{/* Custom Endpoint Toggle` | 在其前添加 Poe toggle |
| `frontend/src/components/CouncilGrid.jsx` | `customLogo` import | 添加 Poe logo import |
| `frontend/src/components/CouncilGrid.jsx` | `custom:` 在 PROVIDER_CONFIG | 添加 `poe` 配置 |
| `frontend/src/components/CouncilGrid.jsx` | `id.startsWith('custom:')` | 在其前添加 Poe 检查 |
| `frontend/src/utils/modelHelpers.js` | `id.startsWith('ollama:')` | 在其前添加 Poe 检查 |
