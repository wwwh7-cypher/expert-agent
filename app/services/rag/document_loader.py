"""
Document Loader

支持加载 TXT、Markdown、PDF 格式的本地文档。
返回 LangChain Document 对象列表，供后续切分和向量化使用。
"""

import os
from pathlib import Path

from langchain_core.documents import Document
from langchain_community.document_loaders import TextLoader


# 支持的文档格式及其对应的加载器
SUPPORTED_EXT = {
    ".txt": "text",
    ".md": "text",
    ".markdown": "text",
    ".pdf": "pdf",
    ".json": "text",
    ".csv": "text",
    ".py": "text",
    ".js": "text",
    ".ts": "text",
    ".html": "text",
    ".css": "text",
    ".yaml": "text",
    ".yml": "text",
    ".toml": "text",
    ".xml": "text",
    ".rst": "text",
}


class DocumentLoader:
    """从本地目录加载文档。

    递归扫描指定目录，加载所有支持的文档格式，
    返回 LangChain Document 列表。
    """

    def __init__(self, encoding: str = "utf-8"):
        self.encoding = encoding

    def load(self, directory: str) -> list[Document]:
        """加载目录下所有支持的文档。

        Args:
            directory: 文档所在的目录路径。

        Returns:
            LangChain Document 对象列表，每个包含 page_content 和 metadata。
        """
        directory = os.path.abspath(directory)
        if not os.path.isdir(directory):
            print(f"[RAG] Documents directory not found: {directory}")
            return []

        all_docs: list[Document] = []
        files_loaded = 0

        for root, dirs, files in os.walk(directory):
            # 跳过隐藏目录
            dirs[:] = [d for d in dirs if not d.startswith(".")]

            for filename in sorted(files):
                if filename.startswith("."):
                    continue

                filepath = os.path.join(root, filename)
                ext = Path(filename).suffix.lower()

                if ext not in SUPPORTED_EXT:
                    continue

                try:
                    docs = self._load_file(filepath, ext)
                    if docs:
                        all_docs.extend(docs)
                        files_loaded += 1
                except Exception as e:
                    print(f"[RAG] Failed to load {filepath}: {e}")

        print(f"[RAG] Loaded {len(all_docs)} chunks from {files_loaded} files")
        return all_docs

    def _load_file(self, filepath: str, ext: str) -> list[Document] | None:
        """根据文件类型选择合适的加载器。"""
        file_type = SUPPORTED_EXT.get(ext, "text")

        if file_type == "pdf":
            return self._load_pdf(filepath)
        else:
            return self._load_text(filepath)

    def _load_text(self, filepath: str) -> list[Document]:
        """加载纯文本/代码文件。"""
        loader = TextLoader(filepath, encoding=self.encoding)
        docs = loader.load()
        # 添加相对路径作为 source metadata
        for doc in docs:
            doc.metadata["source"] = os.path.basename(filepath)
            doc.metadata["filepath"] = filepath
        return docs

    def _load_pdf(self, filepath: str) -> list[Document]:
        """加载 PDF 文件（需要 pypdf）。"""
        try:
            from langchain_community.document_loaders import PyPDFLoader

            loader = PyPDFLoader(filepath)
            docs = loader.load()
            for doc in docs:
                doc.metadata["source"] = os.path.basename(filepath)
                doc.metadata["filepath"] = filepath
            return docs
        except ImportError:
            print(f"[RAG] pypdf not installed, skipping PDF: {filepath}")
            return []
        except Exception as e:
            print(f"[RAG] PDF load error for {filepath}: {e}")
            return []
