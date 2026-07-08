"""
Text Splitter

使用 LangChain 的 RecursiveCharacterTextSplitter 对文档进行智能切分。
支持中英文混合文本的切分策略。
"""

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


# 中英文混合切分分隔符优先级
_DEFAULT_SEPARATORS = [
    "\n\n",     # 段落分隔
    "\n",       # 换行
    "。",       # 中文句号
    "！",       # 中文感叹号
    "？",       # 中文问号
    "；",       # 中文分号
    "，",       # 中文逗号
    ".",        # 英文句号
    "!",        # 英文感叹号
    "?",        # 英文问号
    ";",        # 英文分号
    " ",        # 空格
    "",         # 字符级切分
]


class DocumentSplitter:
    """文档切分器。

    使用 RecursiveCharacterTextSplitter 按分隔符优先级递归切分，
    保证切分后的文本片段在 chunk_size 内且语义尽量完整。
    """

    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        separators: list[str] | None = None,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=separators or _DEFAULT_SEPARATORS,
            length_function=len,
            is_separator_regex=False,
        )

    def split(self, documents: list[Document]) -> list[Document]:
        """将文档列表切分为更小的片段。

        Args:
            documents: 待切分的 LangChain Document 列表。

        Returns:
            切分后的 Document 列表，保留原始 metadata。
        """
        if not documents:
            return []

        chunks = self.splitter.split_documents(documents)
        print(
            f"[RAG] Split {len(documents)} documents into {len(chunks)} chunks "
            f"(chunk_size={self.chunk_size}, overlap={self.chunk_overlap})"
        )
        return chunks
