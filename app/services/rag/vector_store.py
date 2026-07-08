"""
FAISS Vector Store Manager

管理 FAISS 向量索引的创建、加载、添加文档和持久化。
"""

import os

from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_community.vectorstores import FAISS


class VectorStoreManager:
    """FAISS 向量库管理器。

    职责：
    - 从文档构建新的 FAISS 索引
    - 从磁盘加载已有索引
    - 向已有索引添加新文档
    - 持久化索引到磁盘
    """

    def __init__(self, embeddings: Embeddings, persist_dir: str):
        """
        Args:
            embeddings: Embedding 模型实例。
            persist_dir: FAISS 索引持久化目录。
        """
        self.embeddings = embeddings
        self.persist_dir = os.path.abspath(persist_dir)
        self.store: FAISS | None = None
        os.makedirs(self.persist_dir, exist_ok=True)

    def build_from_documents(self, documents: list[Document]) -> FAISS:
        """从文档列表构建新的 FAISS 索引并持久化。

        Args:
            documents: LangChain Document 列表。

        Returns:
            构建好的 FAISS 向量存储实例。
        """
        if not documents:
            print("[RAG] No documents provided, skipping index build")
            return None

        print(f"[RAG] Building FAISS index from {len(documents)} documents ...")
        self.store = FAISS.from_documents(documents, self.embeddings)
        self.save()
        return self.store

    def load(self) -> bool:
        """从磁盘加载已持久化的 FAISS 索引。

        Returns:
            True 表示加载成功，False 表示索引文件不存在。
        """
        index_path = os.path.join(self.persist_dir, "index.faiss")
        if not os.path.exists(index_path):
            print("[RAG] No existing FAISS index found")
            return False

        print(f"[RAG] Loading FAISS index from {self.persist_dir} ...")
        self.store = FAISS.load_local(
            self.persist_dir,
            self.embeddings,
            allow_dangerous_deserialization=True,
        )
        print(f"[RAG] FAISS index loaded ({self.store.index.ntotal} vectors)")
        return True

    def add_documents(self, documents: list[Document]) -> None:
        """向已有索引追加新文档。

        Args:
            documents: 要追加的 LangChain Document 列表。
        """
        if not documents:
            return
        if self.store is None:
            self.build_from_documents(documents)
            return

        print(f"[RAG] Adding {len(documents)} documents to existing index ...")
        self.store.add_documents(documents)
        self.save()

    def save(self) -> None:
        """将当前索引持久化到磁盘。"""
        if self.store is None:
            print("[RAG] No index to save")
            return

        self.store.save_local(self.persist_dir)
        print(f"[RAG] FAISS index saved to {self.persist_dir} "
              f"({self.store.index.ntotal} vectors)")

    def is_built(self) -> bool:
        """检查索引是否已就绪。"""
        return self.store is not None

    def similarity_search(
        self, query: str, k: int = 5
    ) -> list[Document]:
        """基于查询文本的向量相似度检索。

        Args:
            query: 查询文本。
            k: 返回的文档数量。

        Returns:
            与查询最相似的 k 个文档片段。
        """
        if not self.is_built():
            return []
        return self.store.similarity_search(query, k=k)

    def similarity_search_with_score(
        self, query: str, k: int = 5
    ) -> list[tuple[Document, float]]:
        """带相似度得分的检索。

        Args:
            query: 查询文本。
            k: 返回的文档数量。

        Returns:
            (文档, 距离分数) 元组列表，分数越低越相关。
        """
        if not self.is_built():
            return []
        return self.store.similarity_search_with_score(query, k=k)
