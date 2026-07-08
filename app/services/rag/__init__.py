"""
RAG Pipeline

门面模块，统一管理文档加载 → 切分 → 向量化 → 检索的完整 RAG 管线。
应用启动时通过 initialize() 完成索引初始化。
"""

from typing import Optional

from langchain_core.documents import Document

from .embeddings import LocalEmbeddings
from .document_loader import DocumentLoader
from .text_splitter import DocumentSplitter
from .vector_store import VectorStoreManager
from .retriever import RAGRetriever


class RAGPipeline:
    """RAG 管线门面。

    封装 LangChain RAG 的完整流程：
    1. 加载本地文档
    2. 智能切分
    3. 向量化并存入 FAISS
    4. 基于用户查询检索相关片段

    用法:
        # 从配置构建
        rag = RAGPipeline(app.config)
        rag.initialize()

        # 查询
        context = rag.search("什么是 RAG?")
    """

    def __init__(self, config: dict):
        """
        Args:
            config: Flask app.config 或兼容的 dict，需包含:
                - EMBEDDING_MODEL
                - DOCUMENTS_DIR
                - VECTOR_STORE_DIR
                - CHUNK_SIZE
                - CHUNK_OVERLAP
                - RAG_TOP_K
        """
        # 提取配置
        self.documents_dir = config["DOCUMENTS_DIR"]
        self.vector_store_dir = config["VECTOR_STORE_DIR"]
        self.chunk_size = config.get("CHUNK_SIZE", 500)
        self.chunk_overlap = config.get("CHUNK_OVERLAP", 50)
        self.top_k = config.get("RAG_TOP_K", 5)

        # 初始化各组件（使用本地 Qwen3-Embedding-4B 模型，fp16 + 分批处理）
        self.embeddings = LocalEmbeddings(
            model_path=config["EMBEDDING_MODEL"],
            batch_size=config.get("EMBEDDING_BATCH_SIZE", 8),
            device=config.get("EMBEDDING_DEVICE", "auto"),
        )
        self.loader = DocumentLoader()
        self.splitter = DocumentSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
        )
        self.vs = VectorStoreManager(self.embeddings, self.vector_store_dir)
        self.retriever = RAGRetriever(self.vs, top_k=self.top_k)
        self._initialized = False

    def initialize(self) -> "RAGPipeline":
        """初始化 RAG 管线。

        优先从磁盘加载已有 FAISS 索引。
        若索引不存在，则从 DOCUMENTS_DIR 加载文档、
        切分、构建并持久化新索引。

        Returns:
            self，支持链式调用。
        """
        if self._initialized:
            return self

        if self.vs.load():
            self._initialized = True
            return self

        print(f"[RAG] No cached index found, building from {self.documents_dir} ...")
        docs = self.loader.load(self.documents_dir)

        if not docs:
            print("[RAG] No documents found. RAG will be unavailable until "
                  "documents are added to the documents directory.")
            self._initialized = True
            return self

        chunks = self.splitter.split(docs)
        self.vs.build_from_documents(chunks)
        self._initialized = True
        print("[RAG] Pipeline initialization complete")
        return self

    def _ensure_initialized(self) -> None:
        """确保管线已初始化（首次调用时自动触发）。"""
        if not self._initialized:
            self.initialize()

    def search(self, query: str) -> str:
        """检索相关文档并返回格式化的上下文字符串。

        首次调用会自动触发管线初始化（加载模型 + 索引）。

        Args:
            query: 用户查询文本。

        Returns:
            格式化的参考上下文字符串，若无结果则返回空字符串。
        """
        self._ensure_initialized()
        docs = self.retriever.retrieve(query)
        return self.retriever.format_context(docs)

    def search_with_scores(self, query: str) -> list[tuple[Document, float]]:
        """检索并返回带相似度得分的文档列表。

        首次调用会自动触发管线初始化。

        Args:
            query: 用户查询文本。

        Returns:
            (Document, L2距离) 列表。
        """
        self._ensure_initialized()
        return self.retriever.retrieve_with_scores(query)

    def add_documents(self, filepaths: list[str]) -> int:
        """增量添加文档到 RAG 索引。

        Args:
            filepaths: 文件路径列表。

        Returns:
            添加的文档片段数。
        """
        all_docs = []
        for fp in filepaths:
            docs = self.loader._load_file(fp, self._get_ext(fp))
            if docs:
                all_docs.extend(docs)

        if not all_docs:
            return 0

        chunks = self.splitter.split(all_docs)
        self.vs.add_documents(chunks)
        return len(chunks)

    @staticmethod
    def _get_ext(filepath: str) -> str:
        import os
        _, ext = os.path.splitext(filepath)
        return ext.lower()

    @property
    def is_ready(self) -> bool:
        """RAG 管线是否可供查询。"""
        return self.vs.is_built()

    @property
    def vector_count(self) -> int:
        """当前索引中的向量数量。"""
        if not self.vs.is_built():
            return 0
        return self.vs.store.index.ntotal
