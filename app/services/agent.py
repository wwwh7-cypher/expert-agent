"""
Stub Agent Service — 中文版

模拟 AI Agent 的流式文本响应与工具调用。
接入真实 LLM 后替换此模块即可。

--- REPLACE WITH REAL LLM CALL ---
To swap in a real backend:
1. Create a class implementing AgentBackend (see agent_interface.py)
2. Replace generate_stream_events() with streaming LLM calls
--- END REPLACE ---
"""

import random
from datetime import datetime, timezone

# 中文知识库回复模板
_RESPONSES = {
    "code": [
        """这是一个很好的编程问题，让我给你展示一下实现方案：

```python
import asyncio
from typing import AsyncIterator

async def fetch_data(url: str) -> dict:
    \"\"\"异步从远程 API 获取数据。\"\"\"
    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.get(url) as response:
            return await response.json()

async def process_urls(urls: list[str]) -> list[dict]:
    \"\"\"并发处理多个 URL。\"\"\"
    tasks = [fetch_data(url) for url in urls]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return [
        r if not isinstance(r, Exception) else {"error": str(r)}
        for r in results
    ]

# 使用示例
async def main():
    urls = [
        "https://api.example.com/data/1",
        "https://api.example.com/data/2",
    ]
    data = await process_urls(urls)
    for item in data:
        print(item)
```

关于这段代码的关键要点：

1. **`asyncio.gather`** 可以让所有请求同时发起，而不是一个个排队等待
2. **`return_exceptions=True`** 确保某个请求失败不会影响其他请求
3. 每个协程使用独立的 `ClientSession`，生产环境中建议共享同一个 session

需要我进一步解释某个部分吗？""",

        """好问题！让我给你展示一个实用的编程模式：

```javascript
// 使用 async/await 配合完善的错误处理
async function loadUserProfile(userId) {
  try {
    const [profile, posts, followers] = await Promise.all([
      fetch(`/api/users/${userId}`).then(r => r.json()),
      fetch(`/api/users/${userId}/posts`).then(r => r.json()),
      fetch(`/api/users/${userId}/followers`).then(r => r.json()),
    ]);

    return {
      ...profile,
      recentPosts: posts.slice(0, 10),
      followerCount: followers.length,
    };
  } catch (error) {
    console.error('加载用户信息失败:', error);
    throw new Error(`无法加载用户 ${userId} 的信息`);
  }
}
```

这里的 `Promise.all` 并发发起了 3 个 API 请求，比逐个等待快得多。

需要注意的几点：
- 三个请求全部完成后才能拿到结果
- 任何一个失败都会导致整体失败（可用 `Promise.allSettled` 来容忍部分失败）
- 生产环境建议加上超时控制""",
    ],
    "knowledge": [
        """这是一个非常好的问题，让我来为你详细分析：

## 概述

这个问题涉及多个相互关联的维度，我们逐一来看。

### 1. 核心原理

从根本上说，这关乎理解各个组件之间如何相互作用。关键在于**涌现行为**——简单的规则在大规模应用时会产生复杂的整体表现。

### 2. 发展历程

这个领域在过去十年中经历了巨大的演变。早期方法主要依赖基于规则的系统，而现代方法则利用数据驱动技术，能够自动适应新的情况。

### 3. 实际应用

在实践中，你会在以下领域看到它的应用：

| 领域 | 应用场景 | 效果 |
|------|---------|------|
| 医疗健康 | 诊断辅助 | 准确率提升约 15% |
| 金融服务 | 风险评估 | 实时欺诈检测 |
| 教育科技 | 个性化学习 | 自适应课程路径 |

### 4. 常见误区

- **过度依赖自动化**——始终保持人工监督
- **数据质量问题**——垃圾进，垃圾出
- **可扩展性考量**——原型可行的方案未必能规模化

### 5. 未来方向

该领域正朝着更可解释的系统方向发展，既保持高性能，又能清晰地阐述推理过程，有时被称为"可解释 AI"。

你想深入了解哪个方面？""",
    ],
    "comparison": [
        """让我系统地对比这两种方案：

## 对比分析

### 架构差异

**方案 A** 采用单体架构，所有组件紧密耦合：
- 初期开发更简单
- 水平扩展较困难
- 调试定位可能较复杂

**方案 B** 采用微服务架构：
- 初始搭建更复杂
- 每个服务可以独立扩缩容
- 故障隔离更好

### 性能特征

```
方案 A： ████████░░  80 请求/秒  （单实例）
方案 B： ████████████████████░░  200 请求/秒  （集群部署）
```

### 推荐建议

针对你的场景，建议选择**方案 B**，如果满足以下条件：
1. 预期并发用户超过 1000
2. 系统的不同模块有各自独立的负载特征
3. 团队对分布式系统有一定经验

否则，可以从方案 A 开始，等遇到扩展瓶颈时再迁移——过早优化是万恶之源！

需要我展开某个具体方面吗？""",
    ],
    "default": [
        """这是一个很有意思的话题！让我分享一下我的分析：

## 核心要点

这个问题触及了几个相互关联的核心概念，值得深入探讨。

### 关键概念

1. **抽象**——将"做什么"与"怎么做"分离开来
2. **组合**——用简单部件构建复杂系统
3. **涌现**——在系统层面出现的整体属性

### 为什么重要

理解这些原则能帮助你做出更好的架构决策。与其迷失在实现细节中，不如关注那些决定长期可维护性的高层结构。

```python
# 示例：实践中的清晰抽象
class DataProcessor:
    def __init__(self, strategy: ProcessingStrategy):
        self.strategy = strategy

    def process(self, data):
        return self.strategy.execute(data)
```

这种模式让你能够在不修改外围代码的情况下替换处理策略——这正是优秀软件设计的精髓。

### 深入思考

更有趣的是，这些思想与系统思维和复杂性科学中的更广泛原则紧密相连。当你设计一个系统时，你不仅仅是在写代码——你是在创造一个拥有自身规则和行为的小世界。

你想让我深入探讨哪个方向？""",
    ],
}

_TOOL_USE_TRIGGERS = [
    "搜索", "查找", "查询", "数据库", "检索",
    "文件", "文档", "知识库", "参考",
    "数据", "分析", "研究", "信息",
    "search", "find", "look up", "database", "query",
    "file", "document", "reference", "data", "analyze", "research",
]


def _should_use_tools(user_message: str) -> bool:
    """根据用户消息关键词判断是否模拟工具调用。"""
    msg_lower = user_message.lower()
    return any(trigger in msg_lower for trigger in _TOOL_USE_TRIGGERS)


def _classify_query(user_message: str) -> str:
    """基于关键词的中文查询分类。"""
    msg_lower = user_message.lower()
    code_keywords = [
        "代码", "函数", "python", "javascript", "async",
        "await", "class", "api", "接口", "bug", "错误",
        "实现", "写一个", "脚本", "编程", "程序", "怎么写",
        "code", "function", "implement", "write", "script",
    ]
    compare_keywords = [
        "比较", "对比", "区别", "vs", "哪个好", "哪个更好",
        "优缺点", "选择", "之间", "差异",
        "compare", "difference", "versus", "which one", "better",
    ]
    knowledge_keywords = [
        "什么是", "解释", "如何", "为什么", "历史",
        "概念", "理论", "含义", "定义", "原理",
        "怎么工作", "介绍", "概述",
        "what is", "explain", "how does", "why", "concept",
    ]

    code_score = sum(1 for kw in code_keywords if kw in msg_lower)
    compare_score = sum(1 for kw in compare_keywords if kw in msg_lower)
    knowledge_score = sum(1 for kw in knowledge_keywords if kw in msg_lower)

    if code_score >= compare_score and code_score >= knowledge_score and code_score > 0:
        return "code"
    elif compare_score >= knowledge_score and compare_score > 0:
        return "comparison"
    elif knowledge_score > 0:
        return "knowledge"
    return "default"


def simulate_tool_call_search(query: str) -> tuple:
    """模拟知识库搜索工具调用。"""
    call_id = f"call_{random.randint(1000, 9999)}"
    tool_input = {
        "query": query,
        "top_k": random.randint(3, 5),
        "source": "知识库",
    }
    documents = [
        {
            "title": "基础原理深入理解",
            "relevance": 0.95,
            "excerpt": "该主题的核心原理涉及系统化分析和结构化推理。关键发现表明，通过层层递进的方式可以更好地把握整体脉络……",
        },
        {
            "title": "高级模式与最佳实践",
            "relevance": 0.87,
            "excerpt": "业界最佳实践建议采用迭代式方法，配合持续反馈循环。最成功的实施方案往往遵循渐进式改进的策略……",
        },
        {
            "title": "生产系统案例研究",
            "relevance": 0.82,
            "excerpt": "实际部署案例表明，应用这些技术后效率提升了约 40%。值得注意的案例包括知名互联网公司的架构演进……",
        },
    ]
    tool_output = "\n\n".join(
        f"**{d['title']}**（相关度：{d['relevance']:.0%}）\n> {d['excerpt']}"
        for d in documents[: tool_input["top_k"]]
    )
    return call_id, tool_input, tool_output


def simulate_tool_call_file_read() -> tuple:
    """模拟文件读取工具调用。"""
    call_id = f"call_{random.randint(1000, 9999)}"
    filenames = ["config.yaml", "settings.json", "data.csv", "README.md", "utils.py"]
    filename = random.choice(filenames)
    tool_input = {"filename": filename, "encoding": "utf-8"}

    if filename.endswith(".py"):
        content = (
            '"""应用程序工具函数模块。"""\n\n'
            "import json\n"
            "from typing import Any\n\n\n"
            "def load_config(path: str) -> dict[str, Any]:\n"
            '    """从 JSON 文件加载配置。"""\n'
            "    with open(path) as f:\n"
            "        return json.load(f)\n"
        )
    elif filename.endswith(".json"):
        content = (
            '{\n'
            '  "app_name": "ExpertKnowledgeAgent",\n'
            '  "version": "1.0.0",\n'
            '  "max_tokens": 4096,\n'
            '  "temperature": 0.7\n'
            '}'
        )
    else:
        content = f"# {filename}\n\n此文件包含应用程序的配置数据。\n"

    tool_output = f"```\n{content}\n```"
    return call_id, tool_input, tool_output


def generate_stream_events(
    user_message: str,
    history: list[dict],
    delay_ms: int = 30,
    chunk_size: int = 3,
) -> list[dict]:
    """
    生成模拟的 SSE 事件流。

    --- REPLACE WITH REAL LLM CALL ---
    In production, replace this function with:
        async for event in llm_backend.stream_response(messages):
            yield event.to_sse_dict()
    --- END REPLACE ---
    """
    events = []
    query_type = _classify_query(user_message)
    use_tools = _should_use_tools(user_message)

    # 选取回复模板
    templates = _RESPONSES.get(query_type, _RESPONSES["default"])
    response_text = random.choice(templates)

    # 模拟思考阶段
    events.append({"type": "thinking_start"})
    events.append({"type": "thinking_end"})

    # 决定是否模拟工具调用
    tool_calls = []
    if use_tools:
        # 模拟搜索工具调用
        call_id, tool_input, tool_output = simulate_tool_call_search(user_message)
        tool_calls.append(
            {
                "call_id": call_id,
                "tool_name": "搜索知识库",
                "tool_input": tool_input,
                "tool_output": tool_output,
            }
        )

        # 有一定概率增加第二次工具调用
        if random.random() < 0.5:
            call_id2, tool_input2, tool_output2 = simulate_tool_call_file_read()
            tool_calls.append(
                {
                    "call_id": call_id2,
                    "tool_name": "读取文件",
                    "tool_input": tool_input2,
                    "tool_output": tool_output2,
                }
            )

        # 发送工具调用事件
        for tc in tool_calls:
            events.append(
                {
                    "type": "tool_call_start",
                    "tool_name": tc["tool_name"],
                    "tool_input": tc["tool_input"],
                    "call_id": tc["call_id"],
                }
            )
            events.append(
                {
                    "type": "tool_call_progress",
                    "call_id": tc["call_id"],
                    "content": f"正在执行 {tc['tool_name']}...",
                }
            )
            events.append(
                {
                    "type": "tool_call_end",
                    "call_id": tc["call_id"],
                    "tool_output": tc["tool_output"],
                }
            )

    # 在工具调用后添加前缀说明
    if tool_calls:
        prefix = "我已经收集到了一些相关信息。"
        response_text = prefix + response_text

    events.append({"type": "text_start"})

    for i in range(0, len(response_text), chunk_size):
        chunk = response_text[i : i + chunk_size]
        events.append({"type": "text", "content": chunk})

    events.append({"type": "text_end"})

    # 完成事件
    events.append(
        {
            "type": "done",
            "message_id": f"msg_{random.randint(100000, 999999)}",
            "completed_at": datetime.now(timezone.utc).isoformat(),
            "tool_calls": tool_calls if tool_calls else None,
        }
    )

    return events
