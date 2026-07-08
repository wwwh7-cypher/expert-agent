"""
DeepSeek Agent — implements AgentBackend protocol.

基于 DeepSeek API（OpenAI 兼容接口）的流式对话 Agent。
集成 RAG Pipeline，检索本地知识库作为回答上下文。

用法:
    agent = DeepSeekAgent(config, rag_pipeline)
    async for event in agent.stream_response(messages, system_prompt):
        ...  # SSEEvent objects
"""

import asyncio
import queue
import threading
from typing import AsyncIterator

from openai import AsyncOpenAI

from app.services.agent_interface import SSEEvent


# ── RAG 增强的 System Prompt ──

_SYSTEM_PROMPT = """你是一个基于本地知识库的专业问答助手（专家知识体 Agent）。

## 核心原则
1. **知识库优先**：回答问题时，优先参考提供的"参考资料"。
2. **诚实回答**：如果参考资料不足以回答问题，请如实告知用户，绝对不要编造信息。
3. **引用来源**：在回答中引用参考资料的编号（如"根据参考资料 1"），让用户可追溯。
4. **专业严谨**：使用专业、清晰的中文表达，结构化组织回答内容。
5. **适度延伸**：可以在参考资料的基础上进行合理的解释和补充，但要明确区分"资料说明"和"个人理解"。

## 回答格式建议
- 对于复杂问题，使用分点或表格组织信息
- 对于代码问题，提供格式良好的代码示例
- 对于概念性问题，先给出定义再展开说明
"""

_NO_RAG_PROMPT = """你是一个专业的 AI 助手（专家知识体 Agent）。

## 核心原则
1. **诚实回答**：如果问题超出你的知识范围，请如实告知。
2. **专业严谨**：使用专业、清晰的中文表达。
3. **知识范围**：当前没有本地知识库参考，请基于你的训练知识回答。

注意：当前未配置本地知识库，你可以基于训练数据回答问题，但请告知用户你回答的依据。
"""


class DeepSeekAgent:
    """DeepSeek API Agent。

    实现 AgentBackend 协议，集成 RAG 检索增强生成。
    使用 OpenAI 兼容的 SDK 调用 DeepSeek API 进行流式对话。

    属性:
        model: DeepSeek 模型名称（如 deepseek-chat）。
        rag: RAGPipeline 实例（可选）。
    """

    def __init__(self, config: dict, rag_pipeline=None):
        """
        Args:
            config: Flask app.config 或兼容 dict，需包含:
                - DEEPSEEK_API_KEY
                - DEEPSEEK_BASE_URL
                - DEEPSEEK_MODEL
            rag_pipeline: RAGPipeline 实例（可选，无知识库时为 None）。
        """
        api_key = config.get("DEEPSEEK_API_KEY", "")
        base_url = config.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
        # Normalize: ensure URL ends with /v1 for OpenAI-compatible API
        base_url = base_url.rstrip("/")
        if not base_url.endswith("/v1"):
            base_url += "/v1"
        self.model = config.get("DEEPSEEK_MODEL", "deepseek-chat")
        self.rag = rag_pipeline

        if not api_key:
            print("[DeepSeek] WARNING: DEEPSEEK_API_KEY not set. "
                  "Agent will not be able to call the API.")

        self.client = AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
        )

        print(f"[DeepSeek] Agent initialized (model={self.model}, "
              f"base_url={base_url}, rag={'enabled' if rag_pipeline and rag_pipeline.is_ready else 'disabled'})")

    async def stream_response(
        self,
        messages: list[dict],
        system_prompt: str = "",
        tools: list[dict] | None = None,
    ) -> AsyncIterator[SSEEvent]:
        """流式生成 AI 回复（实现 AgentBackend 协议）。

        流程:
        1. 从用户最后一条消息中提取查询
        2. 通过 RAG Pipeline 检索相关文档
        3. 将检索上下文注入 system prompt
        4. 调用 DeepSeek API 流式生成
        5. 将每个文本块封装为 SSEEvent 异步产出

        Args:
            messages: 对话历史 [{"role": "user/assistant", "content": "..."}]
            system_prompt: 自定义 system prompt（为空则使用默认）。
            tools: 工具定义（当前暂不使用）。

        Yields:
            SSEEvent 对象（type="text"）。
        """
        # ── 1. 提取用户查询 ──
        user_query = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_query = msg["content"]
                break

        # ── 2. RAG 检索 ──
        context = ""
        if self.rag is not None:
            try:
                context = await asyncio.to_thread(self.rag.search, user_query)
            except Exception as e:
                print(f"[DeepSeek] RAG search error: {e}")

        # ── 3. 构建 system prompt ──
        base_prompt = system_prompt or (_SYSTEM_PROMPT if context else _NO_RAG_PROMPT)
        if context:
            full_system = (
                f"{base_prompt}\n\n"
                f"## 参考资料（从本地知识库检索）\n\n"
                f"{context}\n"
                f"请基于以上参考资料回答用户问题。"
            )
        else:
            full_system = base_prompt

        # ── 4. 构建消息列表 ──
        api_messages = [{"role": "system", "content": full_system}, *messages]

        # ── 5. 调用 DeepSeek API ──
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=api_messages,
                stream=True,
                temperature=0.7,
                max_tokens=4096,
            )

            async for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                if delta and delta.content:
                    yield SSEEvent(type="text", content=delta.content)

        except Exception as e:
            error_msg = str(e)
            print(f"[DeepSeek] API error: {error_msg}")
            yield SSEEvent(
                type="error",
                content=f"DeepSeek API 调用失败: {error_msg}",
            )

    def stream_sync(
        self,
        messages: list[dict],
        system_prompt: str = "",
        tools: list[dict] | None = None,
    ):
        """同步适配器：将异步流式生成转为同步生成器。

        在独立线程中运行 asyncio event loop，
        通过 queue.Queue 将异步产出的事件传递到同步调用方。

        Args:
            同 stream_response()。

        Yields:
            SSEEvent 对象。
        """
        result_queue: queue.Queue = queue.Queue()

        async def _producer():
            try:
                async for event in self.stream_response(
                    messages, system_prompt, tools
                ):
                    result_queue.put(("data", event))
                result_queue.put(("done", None))
            except Exception as e:
                result_queue.put(("error", e))

        def _run_loop():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(_producer())
            finally:
                loop.close()

        thread = threading.Thread(target=_run_loop, daemon=True)
        thread.start()

        while True:
            try:
                status, value = result_queue.get(timeout=120)
            except queue.Empty:
                yield SSEEvent(
                    type="error",
                    content="请求超时，请稍后重试",
                )
                break

            if status == "done":
                break
            elif status == "error":
                yield SSEEvent(
                    type="error",
                    content=f"内部错误: {value}",
                )
                break
            else:
                yield value
