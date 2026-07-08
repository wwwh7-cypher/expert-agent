"""
RAG Retriever

封装从 FAISS 向量库检索相关文档片段的逻辑，
并格式化为 LLM 可用的上下文字符串。
"""

from langchain_core.documents import Document

from .vector_store import VectorStoreManager


class RAGRetriever:
    """RAG 检索器。

    基于用户查询从向量库中检索最相关的文档片段，
    并格式化为结构化的上下文字符串供 LLM 使用。
    """

    def __init__(
        self,
        vector_store: VectorStoreManager,
        top_k: int = 5,
        score_threshold: float | None = None,
    ):
        """
        Args:
            vector_store: FAISS 向量库管理器。
            top_k: 返回的最大文档片段数。
            score_threshold: 可选的距离阈值（L2 距离），用于过滤低相关度结果。
        """
        self.vs = vector_store
        self.top_k = top_k
        self.score_threshold = score_threshold

    def retrieve(self, query: str) -> list[Document]:
        """检索与查询最相关的文档片段。

        Args:
            query: 用户查询文本。

        Returns:
            按相关度降序排列的 Document 列表。
        """
        if not self.vs.is_built():
            return []

        if self.score_threshold is not None:
            results = self.vs.similarity_search_with_score(query, k=self.top_k)
            # FAISS 返回 L2 距离，越小越相关
            return [
                doc
                for doc, score in results
                if score <= self.score_threshold
            ]

        return self.vs.similarity_search(query, k=self.top_k)

    def retrieve_with_scores(
        self, query: str
    ) -> list[tuple[Document, float]]:
        """检索并返回带相似度分数的结果。

        Args:
            query: 用户查询文本。

        Returns:
            (Document, L2距离) 元组列表。
        """
        if not self.vs.is_built():
            return []

        results = self.vs.similarity_search_with_score(query, k=self.top_k)

        if self.score_threshold is not None:
            results = [
                (doc, score)
                for doc, score in results
                if score <= self.score_threshold
            ]

        return results

    def format_context(
        self,
        docs: list[Document],
        include_scores: bool = False,
    ) -> str:
        """将检索到的文档格式化为 LLM 上下文。

        Args:
            docs: 检索到的 Document 列表。
            include_scores: 是否在输出中包含相关度信息。

        Returns:
            格式化的上下文字符串，可直接注入 LLM prompt。
        """
        if not docs:
            return ""

        parts = []
        for i, doc in enumerate(docs, 1):
            source = doc.metadata.get("source", "未知来源")
            parts.append(f"### 参考资料 {i}（来源：{source}）")
            parts.append(doc.page_content.strip())
            parts.append("")  # 空行分隔

        return "\n".join(parts)
