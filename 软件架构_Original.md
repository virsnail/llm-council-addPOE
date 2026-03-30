# LLM Council Plus 软件架构（全量代码核验版）

> 核验范围：`backend/**/*.py`、`frontend/src/**/*.{js,jsx}`、根目录 `main.py`、`start.sh`、`frontend/vite.config.js`、`frontend/eslint.config.js`  
> 说明：本文件按“可执行代码结构”整理，覆盖每个类、每个函数/方法（包含关键局部函数）。

```mermaid
flowchart TD
    U[用户/浏览器] --> FE[前端 React 应用]
    FE -->|REST/SSE| BE[FastAPI 后端]

    subgraph Frontend["frontend/src"]
      APP[App.jsx\n状态中枢/会话编排]
      CHAT[ChatInterface.jsx\n交互与阶段展示]
      SETTINGS[Settings.jsx\n配置中心]
      API[api.js\nHTTP + SSE 客户端]
      STAGES[Stage1/2/3 + Timer + ThinkBlock]
      APP --> CHAT
      APP --> SETTINGS
      APP --> API
      CHAT --> STAGES
    end

    subgraph Backend["backend"]
      MAIN[main.py\nFastAPI 路由 + SSE]
      COUNCIL[council.py\nStage1/2/3 编排]
      SEARCH[search.py\n搜索聚合/重排/Jina]
      STORAGE[storage.py\n会话存储]
      SETTINGS_PY[settings.py\n配置持久化]
      PROVIDERS[providers/*\n多厂商模型接入]
      OR[openrouter.py]
      OL[ollama_client.py]
      MAIN --> COUNCIL
      MAIN --> SEARCH
      MAIN --> STORAGE
      MAIN --> SETTINGS_PY
      COUNCIL --> PROVIDERS
      PROVIDERS --> OR
      PROVIDERS --> OL
    end

    BE -->|JSON 文件| DATA[data/conversations/*.json\n+ settings.json]
```

---

## 1. 系统分层与职责

- 前端（React）  
  - `App.jsx` 持有全局状态：会话列表、当前会话、SSE 流式事件状态、执行模式、设置弹窗等。  
  - `ChatInterface.jsx` 负责输入、发送、停止、三阶段可视化展示。  
  - `Settings.jsx` 负责配置模型来源、API Key 测试、Prompt 管理、导入导出与重置。  
  - `api.js` 封装全部后端调用（含 SSE 读取分发）。

- 后端（FastAPI）  
  - `main.py` 提供全部 HTTP 与 SSE 路由。  
  - `council.py` 完成三阶段推理编排与汇总。  
  - `providers/*` 统一模型供应商适配层。  
  - `search.py` 提供多搜索源检索、结果重排、全文抓取。  
  - `storage.py` 与 `settings.py` 完成数据持久化。

---

## 2. 端到端数据流

1. 前端 `App.handleSendMessage` 调用 `api.sendMessageStream`。  
2. 后端 `POST /api/conversations/{id}/message/stream` 进入 `send_message_stream`。  
3. 后端按执行模式执行：  
   - 可选搜索（`perform_web_search`）  
   - Stage1（`stage1_collect_responses`）  
   - Stage2（`stage2_collect_rankings` + `calculate_aggregate_rankings`）  
   - Stage3（`stage3_synthesize_final`）  
4. SSE 事件流回前端，前端按事件类型增量更新消息结构。  
5. 后端将最终消息写入 `data/conversations/*.json`，前端刷新会话列表。

---

## 3. 后端详细架构（逐文件）

## `backend/main.py`
- 类（Pydantic）
  - `CreateConversationRequest`
  - `SendMessageRequest`
  - `ConversationMetadata`
  - `Conversation`
  - `UpdateSettingsRequest`
  - `TestTavilyRequest`
  - `TestBraveRequest`
  - `TestSerperRequest`
  - `TestOpenRouterRequest`
  - `TestProviderRequest`
  - `TestOllamaRequest`
  - `TestCustomEndpointRequest`

- 路由函数
  - `root`
  - `list_conversations`
  - `create_conversation`
  - `get_conversation`
  - `delete_conversation`
  - `send_message_stream`
    - 局部函数：`event_generator`
  - `get_app_settings`
  - `get_default_settings`
  - `update_app_settings`
  - `get_direct_models`
  - `test_tavily_api`
  - `test_brave_api`
  - `test_serper_api`
  - `test_provider_api`
  - `get_ollama_tags`
  - `test_ollama_connection`
  - `test_custom_endpoint`
  - `get_custom_endpoint_models`
  - `get_openrouter_models`
  - `test_openrouter_api`

- 运行入口
  - `if __name__ == "__main__": uvicorn.run(...)`

---

## `backend/council.py`
- 全局对象
  - `PROVIDERS`（provider 实例表）

- 顶层函数
  - `get_provider_for_model`
  - `query_model`
  - `query_models_parallel`
    - 局部函数：`_query_safe`
  - `stage1_collect_responses`
    - 局部函数：`_query_safe`
  - `stage2_collect_rankings`
    - 局部函数：`_query_safe`
  - `stage3_synthesize_final`
  - `parse_ranking_from_text`
  - `calculate_aggregate_rankings`
  - `generate_conversation_title`
  - `generate_search_query`

---

## `backend/search.py`
- 类
  - `SearchProvider(Enum)`

- 顶层函数
  - `get_keyword_extractor`
  - `detect_query_intent`
  - `optimize_search_query`
  - `_tokenize`
  - `score_result_relevance`
  - `rerank_results`
  - `_preprocess_query`
  - `extract_search_keywords`
  - `get_async_client`
  - `get_sync_client`
  - `perform_web_search`
  - `_search_duckduckgo`
    - 局部函数：`_do_ddgs_search`
    - 局部函数：`fetch_with_index`
  - `_fetch_with_jina_sync`
  - `_fetch_with_jina`
  - `_search_tavily`
  - `_search_brave`
  - `_search_serper`
    - 局部函数：`fetch_with_index`

---

## `backend/storage.py`
- 顶层函数
  - `ensure_data_dir`
  - `get_conversation_path`
  - `get_index_path`
  - `_load_index`
  - `_save_index`
  - `rebuild_index`
  - `_update_index_entry`
  - `_remove_from_index`
  - `create_conversation`
  - `get_conversation`
  - `save_conversation`
  - `list_conversations`
  - `add_user_message`
  - `add_assistant_message`
  - `add_error_message`
  - `update_conversation_title`
  - `delete_conversation`

---

## `backend/settings.py`
- 类
  - `Settings(BaseModel)`

- 顶层函数
  - `get_settings`
  - `save_settings`
  - `update_settings`

---

## `backend/config.py`
- 顶层函数
  - `get_openrouter_api_key`
  - `get_ollama_base_url`
  - `get_council_models`
  - `get_chairman_model`

- 常量
  - `OPENROUTER_API_URL`
  - `DATA_DIR`
  - 兼容常量：`OPENROUTER_API_KEY`、`COUNCIL_MODELS`、`CHAIRMAN_MODEL`

---

## `backend/openrouter.py`
- 顶层函数
  - `query_model`
  - `query_models_parallel`
  - `fetch_models`

---

## `backend/ollama_client.py`
- 顶层函数
  - `query_model`
  - `query_models_parallel`

---

## `backend/providers/base.py`
- 类
  - `LLMProvider(ABC)`
    - `query`（抽象）
    - `get_models`（抽象）
    - `validate_key`（抽象）

---

## `backend/providers/openai.py`
- 类
  - `OpenAIProvider(LLMProvider)`
    - `_get_api_key`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/anthropic.py`
- 类
  - `AnthropicProvider(LLMProvider)`
    - `_get_api_key`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/google.py`
- 类
  - `GoogleProvider(LLMProvider)`
    - `_get_api_key`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/mistral.py`
- 类
  - `MistralProvider(LLMProvider)`
    - `_get_api_key`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/deepseek.py`
- 类
  - `DeepSeekProvider(LLMProvider)`
    - `_get_api_key`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/groq.py`
- 类
  - `GroqProvider(LLMProvider)`
    - `_get_api_key`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/openrouter.py`
- 类
  - `OpenRouterProvider(LLMProvider)`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/ollama.py`
- 类
  - `OllamaProvider(LLMProvider)`
    - `query`
    - `get_models`
    - `validate_key`

## `backend/providers/custom_openai.py`
- 类
  - `CustomOpenAIProvider(LLMProvider)`
    - `_get_config`
    - `query`
    - `get_models`
    - `validate_connection`
    - `validate_key`

---

## `backend/prompts.py`
- 无类、无函数（仅 Prompt 常量）
  - `STAGE1_PROMPT_DEFAULT`
  - `STAGE1_SEARCH_CONTEXT_TEMPLATE`
  - `STAGE2_PROMPT_DEFAULT`
  - `STAGE3_PROMPT_DEFAULT`
  - `TITLE_PROMPT_DEFAULT`

## `backend/__init__.py`
- 无类、无函数

---

## 4. 前端详细架构（逐文件）

## `frontend/src/main.jsx`
- 无命名函数（直接执行 `createRoot(...).render(...)`）

---

## `frontend/src/App.jsx`
- 组件
  - `App`

- 内部函数
  - `checkInitialSetup`
  - `handleSettingsClose`
  - `handleOpenSettings`
  - `saveExecutionMode`（`useEffect` 内局部）
  - `testOllamaConnection`
  - `loadConversations`
  - `loadConversation`
  - `handleNewConversation`
  - `handleSelectConversation`
  - `handleDeleteConversation`
  - `handleAbort`
  - `handleSendMessage`
  - `handleMobileSelectConversation`
  - `handleMobileNewConversation`
  - `handleMobileOpenSettings`

---

## `frontend/src/api.js`
- 顶层函数
  - `getApiBase`

- `api` 对象方法
  - `listConversations`
  - `createConversation`
  - `getConversation`
  - `deleteConversation`
  - `sendMessage`
  - `getSettings`
  - `testTavilyKey`
  - `testOpenRouterKey`
  - `testBraveKey`
  - `testSerperKey`
  - `testProviderKey`
  - `testOllamaConnection`
  - `testCustomEndpoint`
  - `getCustomEndpointModels`
  - `getModels`
  - `getOllamaModels`
  - `getDirectModels`
  - `getDefaultSettings`
  - `updateSettings`
  - `sendMessageStream`

---

## `frontend/src/utils/modelHelpers.js`
- 顶层函数
  - `getModelVisuals`
  - `getShortModelName`

---

## `frontend/src/components/ChatInterface.jsx`
- 组件
  - `ChatInterface`

- 内部函数
  - `scrollToBottom`
  - `handleSubmit`
  - `handleKeyDown`

---

## `frontend/src/components/CouncilGrid.jsx`
- 顶层函数
  - `getProviderInfo`
  - `getModelDisplayName`

- 组件
  - `CouncilGrid`

- 内部函数
  - `handleMouseEnter`
  - `handleMouseMove`
  - `handleMouseLeave`

---

## `frontend/src/components/ExecutionModeToggle.jsx`
- 组件
  - `ExecutionModeToggle`

---

## `frontend/src/components/SearchableModelSelect.jsx`
- 组件
  - `SearchableModelSelect`

---

## `frontend/src/components/Sidebar.jsx`
- 组件
  - `Sidebar`

- 内部函数
  - `handleAbortClick`
  - `handleDeleteClick`
  - `handleConfirmDelete`
  - `handleCancelDelete`

---

## `frontend/src/components/Stage1.jsx`
- 组件
  - `Stage1`
  - `Stage1Skeleton`

- 内部函数
  - `handleCopy`

---

## `frontend/src/components/Stage2.jsx`
- 顶层函数
  - `deAnonymizeText`
  - `hexToRgb`

- 组件
  - `Stage2`
  - `Stage2Skeleton`

- 内部函数
  - `handleCopy`

---

## `frontend/src/components/Stage3.jsx`
- 组件
  - `Stage3`
  - `Stage3Skeleton`

- 内部函数
  - `handleCopy`

---

## `frontend/src/components/StageTimer.jsx`
- 组件
  - `StageTimer`

- 内部函数
  - `formatTime`

---

## `frontend/src/components/SearchContext.jsx`
- 顶层函数
  - `parseSearchResults`

- 组件
  - `SearchContext`

---

## `frontend/src/components/ThinkBlockRenderer.jsx`
- 组件
  - `ThinkBlock`
  - `ThinkBlockRenderer`

---

## `frontend/src/components/common/Skeleton.jsx`
- 组件
  - `Skeleton`

---

## `frontend/src/components/Settings.jsx`
- 组件
  - `Settings`

- 内部函数（含关键局部函数）
  - `checkChanges`（`useEffect` 内局部）
  - `getNewFilter`
  - `loadSettings`
  - `loadModels`
  - `loadOllamaModels`
  - `loadCustomEndpointModels`
  - `handleTestCustomEndpoint`
  - `handleTestSerper`
  - `handleTestTavily`
  - `handleTestBrave`
  - `handleTestOpenRouter`
  - `handleTestGroq`
  - `handleTestOllama`
  - `handleCouncilModelChange`
  - `handleMemberFilterChange`
  - `getRateLimitWarning`
  - `handleFeelingLucky`
    - 局部函数：`pickRandom`
    - 局部函数：`getFilterForModel`
  - `handleAddCouncilMember`
  - `handleRemoveCouncilMember`
  - `handlePromptChange`
  - `handleResetPrompt`
  - `handleResetToDefaults`
  - `confirmResetToDefaults`
  - `handleTestDirectKey`
  - `handleExportCouncil`
  - `handleImportCouncil`
  - `handleSave`
  - `isDirectProviderConfigured`
  - `filterByRemoteLocal`

---

## `frontend/src/components/settings/ProviderSettings.jsx`
- 常量
  - `PROVIDER_ICONS`
  - `DIRECT_PROVIDERS`

- 组件
  - `ProviderSettings`

---

## `frontend/src/components/settings/CouncilConfig.jsx`
- 常量
  - `DIRECT_PROVIDERS`

- 组件
  - `CouncilConfig`

- 内部函数
  - `isSourceConfigured`
  - `filterByRemoteLocal`
  - `getMemberFilter`

---

## `frontend/src/components/settings/PromptSettings.jsx`
- 组件
  - `PromptSettings`

---

## `frontend/src/components/settings/SearchSettings.jsx`
- 常量
  - `SEARCH_PROVIDERS`

- 组件
  - `SearchSettings`

---

## 5. 根目录与构建配置代码

## `main.py`
- 顶层函数
  - `main`

## `start.sh`
- 无 shell 函数定义（仅命令脚本）

## `frontend/vite.config.js`
- 无自定义函数定义（使用 `defineConfig(...)` 导出配置）

## `frontend/eslint.config.js`
- 无自定义函数定义（使用 `defineConfig(...)` 导出配置）

---

## 6. 关键依赖关系（维护必读）

- 前端 `api.sendMessageStream` 对应后端 `send_message_stream` 的 SSE 事件协议，事件类型包括：  
  `search_start/search_complete/stage1_start/stage1_init/stage1_progress/stage1_complete/stage2_start/stage2_init/stage2_progress/stage2_complete/stage3_start/stage3_complete/title_complete/complete/error`。

- `council.py` 的 `PROVIDERS` 是模型路由中心，`model_id` 前缀决定 provider（如 `openai:`、`ollama:`、`custom:`）。

- `settings.py` 是配置单一真源，`config.py` 与 providers 通过它取动态配置。

- `storage.py` 为会话文件存储层，`main.py` 通过其进行会话 CRUD 与消息写入。

- `search.py` 独立搜索策略：DuckDuckGo 有 intent 检测与重排；Tavily/Brave/Serper 走各自 API；Jina 抓取全文。

---

## 7. 准确性声明与后续维护建议

- 本文档基于当前仓库源码逐文件核验生成，可作为重构与二次开发基线。  
- 任何新增/重命名函数、组件、路由、provider 后，应同步更新本文件对应章节。  
- 优先保持以下映射稳定：  
  - 前端 SSE 事件处理分支（`App.handleSendMessage`）  
  - 后端 SSE 事件生产（`main.py/send_message_stream`）  
  - Provider 前缀路由（`council.py/get_provider_for_model`）

