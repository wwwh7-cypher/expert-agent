# 专家知识体 Agent

基于 **Flask + LangChain + FAISS + DeepSeek** 的 RAG（检索增强生成）智能问答系统。将本地知识文档向量化存入 FAISS 索引，结合云端 DeepSeek 大模型提供专业、可溯源的流式回答。前端采用 Claude Code 风格界面，支持 SSE 流式对话、Markdown 渲染、代码高亮。

---

## 架构概览

```
用户提问
  ↓
Flask SSE Endpoint (POST /api/chat/stream)
  ↓
DeepSeekAgent.stream_response()
  ├─ ① RAGPipeline.search(query)     → FAISS 向量检索
  ├─ ② 检索结果注入 System Prompt      → 参考上下文
  └─ ③ DeepSeek API 流式生成          → deepseek-v4-flash
  ↓
SSE 逐字推送到前端 (type: text)
```

---

## 功能特性

| 模块 | 说明 |
|------|------|
| 🤖 **RAG 增强生成** | LangChain + FAISS，本地知识库检索，回答可溯源至原文 |
| 🧠 **DeepSeek 大模型** | deepseek-v4-flash，高质量中文流式对话 |
| 🔍 **本地 Embedding** | Qwen3-Embedding-4B，2560 维向量，支持 CPU/GPU 自动切换 |
| 🚀 **GPU 加速** | 自动检测 CUDA，有显卡时 embedding 速度提升 10-50 倍 |
| 📄 **多格式文档** | TXT / Markdown / PDF / 代码文件，自动加载与分块 |
| ✂️ **智能切分** | 中英文混合分隔符优先级的递归切分策略 |
| 💾 **索引持久化** | FAISS 索引自动保存至磁盘，重启秒级加载 |
| ⚡ **延迟加载** | 模型首次使用时加载，应用启动 < 1 秒，避免 OOM 崩溃 |
| ⚡ **SSE 流式响应** | 逐字打字机效果，流畅实时交互 |
| 💬 **多会话管理** | 侧边栏切换/创建/删除对话，自动生成标题 |
| 📝 **Markdown 渲染** | GFM 表格/列表/引用/链接，marked.js 渲染 |
| 🌈 **代码高亮** | highlight.js 自动识别语言，一键复制 |
| 🔧 **工具调用面板** | 可展开的折叠面板，展示工具输入输出 |
| 🔌 **Agent 协议** | `AgentBackend` 标准化协议，可接入其他 LLM |

---

## 快速开始

### 环境要求

- Python 3.10+
- Qwen3-Embedding-4B 本地模型（放置在项目根目录 `Qwen3-Embedding-4B/`）
- DeepSeek API Key（[获取地址](https://platform.deepseek.com/)）
- （可选）NVIDIA 显卡 + 8GB 以上显存，用于 GPU 加速 embedding

### 安装与配置

```bash
# 1. 克隆仓库
git clone https://gitcode.com/qq_45594175/Project
cd Project

# 2. 安装 Python 依赖
pip install -r requirements.txt

# 3. 下载 Embedding 模型（约 8 GB）
# 方式一：通过 huggingface-cli
huggingface-cli download Qwen/Qwen3-Embedding-4B --local-dir Qwen3-Embedding-4B

# 方式二：通过 modelscope（国内推荐）
pip install modelscope
python -c "from modelscope import snapshot_download; snapshot_download('Qwen/Qwen3-Embedding-4B', local_dir='Qwen3-Embedding-4B')"

# 4. 配置环境变量
cp .env.example .env
# 编辑 .env，填入你的 DeepSeek API Key
```

编辑 `.env` 文件：

```env
# DeepSeek API
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash

# Embedding 模型（本地路径，默认项目根目录下的 Qwen3-Embedding-4B/）
EMBEDDING_MODEL=Qwen3-Embedding-4B

# 设备选择: "auto"（自动检测 CUDA）, "cpu", "cuda"
# GPU 可大幅加速 embedding 计算（建议 8GB+ 显存）
EMBEDDING_DEVICE=auto

# RAG 参数
RAG_TOP_K=5
CHUNK_SIZE=500
CHUNK_OVERLAP=50
EMBEDDING_BATCH_SIZE=8

# Flask 配置
FLASK_CONFIG=development
FLASK_HOST=127.0.0.1
FLASK_PORT=5000
SECRET_KEY=change-me-in-production
```

### 添加知识文档

将文档放入 `data/documents/` 目录：

```bash
cp 企业知识库.txt data/documents/
cp 产品手册.md     data/documents/
cp 技术文档.pdf    data/documents/
```

支持的格式：`.txt` `.md` `.pdf` `.json` `.csv` `.yaml` `.py` `.js` `.html` `.css` 等。

### 离线构建索引（推荐）

首次使用或添加新文档后，先运行离线构建脚本生成向量索引。脚本不启动 Flask，只做文档加载 → 切分 → 向量化 → FAISS 持久化：

```bash
python scripts/build_index.py           # 首次构建（已有索引则跳过）
python scripts/build_index.py --force   # 强制重建
python scripts/build_index.py --documents-dir /path/to/docs  # 指定文档目录
```

构建完成后，索引文件保存在 `data/faiss_index/index.faiss` 和 `index.pkl`。后续启动时自动从磁盘加载，**无需重建**。

### 启动

```bash
python run.py
```

打开浏览器访问 **http://127.0.0.1:5000**

**启动流程：**
1. Flask 应用启动（< 1 秒，不加载模型）
2. 首次发送消息时，自动加载 Qwen3-Embedding-4B 模型 + FAISS 索引
3. 加载完成后即可正常对话，索引持久化在磁盘上，后续重启秒级恢复

---

## GPU 加速

### 自动检测

`EMBEDDING_DEVICE=auto`（默认）时，系统自动检测 CUDA 可用性：

- **有 NVIDIA 显卡**：模型加载到 GPU，embedding 速度提升 10-50 倍
- **无显卡**：回退到 CPU，功能完全一致

启动时会打印设备信息：
```
[RAG] CUDA 已检测到 (NVIDIA GeForce RTX 4060)，使用 GPU 运行 embedding 模型
```

### 手动指定

```env
# 强制 GPU（不可用时抛错）
EMBEDDING_DEVICE=cuda

# 强制 CPU
EMBEDDING_DEVICE=cpu
```

### 显存要求

Qwen3-Embedding-4B 在 fp16 精度下约占用 **8 GB 显存**。确保你的显卡有足够的显存余量。如果显存不足，可以：
- 使用 `EMBEDDING_DEVICE=cpu` 回退到 CPU
- 考虑使用更小的 embedding 模型（替换 `EMBEDDING_MODEL` 路径）

---

## 项目结构

```
expert-knowledge-agent/
├── run.py                            # 应用入口
├── config.py                         # 配置管理（Dev / Prod / Test）
├── requirements.txt                  # Python 依赖
├── .env.example                      # 环境变量模板
├── Qwen3-Embedding-4B/               # 本地 Embedding 模型（~8 GB）
├── scripts/
│   └── build_index.py                # 离线 FAISS 索引构建脚本
├── app/
│   ├── __init__.py                   # Flask 工厂 + RAG/Agent 初始化
│   ├── routes/
│   │   ├── pages.py                  # GET  /              → 服务 SPA 页面
│   │   ├── chat.py                   # POST /api/chat/stream → SSE 流式聊天
│   │   └── sessions.py              # CRUD /api/sessions    → 会话管理
│   ├── services/
│   │   ├── rag/                      # RAG 检索管线
│   │   │   ├── __init__.py           # RAGPipeline 门面
│   │   │   ├── embeddings.py         # Qwen3 LocalEmbeddings（2560 维）
│   │   │   ├── document_loader.py    # 文档加载器
│   │   │   ├── text_splitter.py      # 递归文本切分器
│   │   │   ├── vector_store.py       # FAISS 索引管理器
│   │   │   └── retriever.py          # 向量检索 + 上下文格式化
│   │   ├── deepseek_agent.py         # DeepSeek Agent
│   │   ├── agent.py                  # Stub Agent（模拟回复，无 API Key 时备用）
│   │   ├── agent_interface.py        # AgentBackend 协议 + SSEEvent
│   │   └── session_manager.py        # JSON 会话持久化
│   ├── models/
│   │   ├── message.py                # Message + ToolCall 数据模型
│   │   └── session.py                # Session 数据模型
│   ├── static/
│   │   ├── css/                      # 8 个模块化样式表
│   │   └── js/                       # 7 个 ES Module（Store / API / Chat / Markdown …）
│   └── templates/
│       └── index.html                # SPA 外壳
└── data/
    ├── documents/                    # 待索引的本地知识文档
    ├── faiss_index/                  # FAISS 索引持久化（index.faiss + index.pkl）
    └── *.json                        # 会话历史文件
```

---

## 使用指南

### 完整使用流程

```bash
# ① 首次设置
cp .env.example .env                 # 编辑 .env，填入 API Key
pip install -r requirements.txt

# ② 下载 embedding 模型（任选一种方式）
huggingface-cli download Qwen/Qwen3-Embedding-4B --local-dir Qwen3-Embedding-4B

# ③ 添加知识文档
cp your-docs.pdf data/documents/

# ④ 离线构建索引（推荐，GPU 加速下几分钟完成）
python scripts/build_index.py

# ⑤ 启动
python run.py
# 打开 http://127.0.0.1:5000 即可使用
```

### 增量更新文档

添加新文档后重建索引：

```bash
cp new-doc.pdf data/documents/
python scripts/build_index.py --force    # 强制重建索引
```

或者直接重启应用，首次检索时会自动检测并重建（但不如离线脚本快，因为阻塞在首次请求上）。

### 重建索引

```bash
rm -rf data/faiss_index/index.faiss data/faiss_index/index.pkl
python scripts/build_index.py
```

---

## API 接口

### 会话管理

| 方法 | 路径 | 说明 |
|------|------|------|
| `GET` | `/api/sessions` | 获取所有会话列表 |
| `POST` | `/api/sessions` | 创建新会话 |
| `GET` | `/api/sessions/<id>` | 获取会话详情（含消息） |
| `DELETE` | `/api/sessions/<id>` | 删除会话 |
| `PATCH` | `/api/sessions/<id>/title` | 更新会话标题 |

### 流式聊天

```http
POST /api/chat/stream
Content-Type: application/json

{
  "session_id": "d86a83bda93d",
  "message": "数据库索引的 B+ 树结构如何工作？"
}
```

**SSE 事件流：**

| 事件类型 | 说明 |
|---------|------|
| `thinking_start` → `thinking_end` | 思考阶段 |
| `text_start` → `text` (×N) → `text_end` | 流式文本输出 |
| `done` | 完成（含 `message_id`、`completed_at`） |
| `error` | 错误（含 `content` 错误描述） |

---

## 配置说明

| 变量 | 默认值 | 说明 |
|------|--------|------|
| `FLASK_CONFIG` | `development` | `development` / `production` / `testing` |
| `FLASK_HOST` | `127.0.0.1` | 监听地址 |
| `FLASK_PORT` | `5000` | 监听端口 |
| `SECRET_KEY` | `dev-secret-…` | Flask 会话密钥 |
| `DEEPSEEK_API_KEY` | — | DeepSeek API 密钥（**必填**） |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API 基础地址 |
| `DEEPSEEK_MODEL` | `deepseek-v4-flash` | 模型名称 |
| `EMBEDDING_MODEL` | `Qwen3-Embedding-4B` | 本地模型路径（相对/绝对） |
| `EMBEDDING_DEVICE` | `auto` | 设备选择：`auto`（自动检测）/ `cpu` / `cuda` |
| `EMBEDDING_BATCH_SIZE` | `8` | embedding 批次大小（GPU 可适当增大） |
| `RAG_TOP_K` | `5` | 每次检索返回的文档片段数 |
| `CHUNK_SIZE` | `500` | 文档切分大小（字符数） |
| `CHUNK_OVERLAP` | `50` | 相邻片段重叠长度 |
| `MAX_MESSAGES_PER_SESSION` | `500` | 单会话最大消息数 |

---

## 文档管理

### 支持的格式

| 类型 | 扩展名 |
|------|--------|
| 文本 | `.txt` `.json` `.csv` `.yaml` `.yml` `.toml` `.xml` `.rst` |
| Markdown | `.md` `.markdown` |
| PDF | `.pdf`（需 pypdf） |
| 代码 | `.py` `.js` `.ts` `.html` `.css` |

---

## 接入其他模型

项目通过 `AgentBackend` 协议实现 LLM 解耦：

```python
# app/agent_interface.py
class AgentBackend(Protocol):
    async def stream_response(
        self, messages: list[dict], system_prompt: str, tools: list[dict] | None
    ) -> AsyncIterator[SSEEvent]: ...
```

接入新 LLM 只需实现该协议，然后在 `app/__init__.py` 中替换 `DeepSeekAgent` 即可。详细示例见 `app/services/agent_interface.py` 文件注释。

---

## 常见问题

### Q: Qwen3-Embedding-4B 模型在哪里下载？

```bash
# HuggingFace
huggingface-cli download Qwen/Qwen3-Embedding-4B --local-dir Qwen3-Embedding-4B

# ModelScope（国内推荐）
pip install modelscope
python -c "from modelscope import snapshot_download; snapshot_download('Qwen/Qwen3-Embedding-4B', local_dir='Qwen3-Embedding-4B')"
```

下载后确保目录结构包含 `model.safetensors`、`config.json`、`tokenizer.json` 等文件。

### Q: 如何启用 GPU 加速？

无需额外配置。默认 `EMBEDDING_DEVICE=auto` 会自动检测 NVIDIA 显卡：

- 有显卡：自动使用 GPU，启动时打印 `CUDA 已检测到 (显卡型号)`
- 无显卡：自动回退 CPU

确保安装了 CUDA 版 PyTorch：
```bash
pip install torch --index-url https://download.pytorch.org/whl/cu121
```

### Q: 每次启动都要重建索引吗？

**不需要。** 索引构建一次后持久存储在 `data/faiss_index/` 目录。后续启动直接加载（< 1 秒）。建议使用离线构建脚本：

```bash
python scripts/build_index.py    # 只构建一次
python run.py                    # 之后每次启动自动加载已有索引
```

### Q: 启动时崩溃（Segmentation fault）怎么办？

这是旧版本的问题，已通过延迟加载修复。模型不再在启动时加载，而是在首次发送消息时才触发。如果你还有这个问题，确认：

1. 代码已更新到最新版本
2. `run.py` 中包含 `use_reloader=False`（避免 Werkzeug reloader 重复加载模型）

### Q: 应用启动很快但首次消息很慢？

这是正常的延迟加载行为：模型和索引在首次检索时才初始化。之后的请求会很快。如果希望提前加载，可以在启动后先发送一条任意消息触发初始化。

### Q: 如何更换其他 Embedding 模型？

在 `.env` 中设置路径，任何 sentence-transformers 兼容模型均可：

```env
EMBEDDING_MODEL=/path/to/your/model
```

### Q: DeepSeek API 调用失败？

- 确认 API Key 有效且有余额
- 确认网络可访问 `https://api.deepseek.com`
- 如使用代理，设置 `HTTPS_PROXY` 环境变量

### Q: 检索不到相关内容？

- 确认 `data/documents/` 中有相关文档
- 调整 `RAG_TOP_K`（增大检索数量，默认 5）
- 调整 `CHUNK_SIZE`（减小切分粒度，避免信息过于碎片化）

### Q: GPU 显存不足（OOM）？

- 将 `EMBEDDING_DEVICE` 设为 `cpu`
- 减小 `EMBEDDING_BATCH_SIZE`（默认 8，可降到 4 或 2）

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端框架 | Flask 3.x |
| RAG 框架 | LangChain 0.3+ |
| 向量数据库 | FAISS (CPU) |
| Embedding | Qwen3-Embedding-4B（2560 维，CPU/GPU 自适应） |
| 大模型 | DeepSeek API (deepseek-v4-flash) |
| 实时通信 | Server-Sent Events (SSE) |
| 前端架构 | Vanilla JS (ES Modules) + Pub/Sub Store |
| Markdown | marked.js 12.x |
| 代码高亮 | highlight.js 11.x |
| 持久化 | JSON 文件 + FAISS 索引 |
| 部署 | Gunicorn |

---

## 许可证

MIT License
