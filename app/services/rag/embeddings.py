"""
Local Embedding Model — Qwen3-Embedding-4B

封装 sentence-transformers 加载本地 Qwen3-Embedding-4B 模型，
实现 LangChain 兼容的 Embeddings 接口。

内存优化：使用 fp16 加载（~7.6 GB，比 fp32 节省约一半），
encode 分批处理避免峰值 OOM。
"""

import torch
from langchain_core.embeddings import Embeddings


def _resolve_device(device_spec: str) -> str:
    """将 EMBEDDING_DEVICE 配置解析为具体的 torch 设备字符串。

    Args:
        device_spec: "auto"（自动检测 CUDA）、"cpu" 或 "cuda"。

    Returns:
        可用于 SentenceTransformer device 参数的字符串（"cuda" 或 "cpu"）。

    Raises:
        ValueError: device_spec 不是允许的值。
        RuntimeError: 显式指定 "cuda" 但 CUDA 不可用。
    """
    allowed = {"auto", "cpu", "cuda"}
    normalized = device_spec.strip().lower()
    if normalized not in allowed:
        raise ValueError(
            f"EMBEDDING_DEVICE 必须为 {allowed} 之一，当前值为 '{device_spec}'"
        )

    if normalized == "cpu":
        return "cpu"
    if normalized == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError(
                "EMBEDDING_DEVICE=cuda 但 CUDA 不可用。"
                "请设置 EMBEDDING_DEVICE=cpu 或安装 CUDA 版 PyTorch。"
            )
        return "cuda"

    # "auto": 自动检测
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        print(f"[RAG] CUDA 已检测到 ({gpu_name})，使用 GPU 运行 embedding 模型")
        return "cuda"
    print("[RAG] CUDA 不可用，使用 CPU 运行 embedding 模型")
    return "cpu"


class LocalEmbeddings(Embeddings):
    """本地 Qwen3 Embedding 模型封装。

    通过 sentence-transformers 以 fp16 精度加载本地模型文件。
    向量维度 2560，使用 cosine 相似度。

    模型采用延迟加载：首次调用 embed_documents/embed_query 时才加载，
    避免 create_app() 阶段阻塞应用启动。

    Query 自动添加 Qwen3 官方 instruct prompt 前缀。
    encode 按 batch_size 分批处理，控制内存峰值。
    """

    # Qwen3-Embedding 推荐的 query 前缀
    _QUERY_PROMPT = (
        "Instruct: Given a web search query, retrieve relevant passages "
        "that answer the query\nQuery: "
    )

    def __init__(self, model_path: str, batch_size: int = 8,
                 device: str = "auto"):
        """
        Args:
            model_path: 本地模型目录路径。
            batch_size: encode 时的批次大小，默认 8（可根据内存调整）。
            device: 设备选择，"auto"（自动检测 CUDA）、"cpu" 或 "cuda"。
        """
        self.model_path = model_path
        self.batch_size = batch_size
        self._device_spec = device
        self._device = None         # 解析后的设备，首次使用时确定
        self.model = None           # 延迟加载：首次 encode 时才初始化
        self._dim = None

    def _ensure_model_loaded(self):
        """确保模型已加载（首次调用时触发）。"""
        if self.model is not None:
            return

        from sentence_transformers import SentenceTransformer

        self._device = _resolve_device(self._device_spec)

        print(f"[RAG] Loading embedding model "
              f"(device={self._device}, fp16, batch_size={self.batch_size}): "
              f"{self.model_path} ...")

        self.model = SentenceTransformer(
            self.model_path,
            device=self._device,
            model_kwargs={
                "torch_dtype": torch.float16,
                "trust_remote_code": True,
                "low_cpu_mem_usage": True,  # 关键：逐分片加载，峰值内存减半
            },
        )
        self._dim = self.model.get_embedding_dimension()
        print(f"[RAG] Embedding model loaded. Dimension: {self._dim}")

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        """批量嵌入文档，按 batch_size 分批处理以控制内存。

        Args:
            texts: 待嵌入的文档文本列表。

        Returns:
            2560 维归一化向量列表。
        """
        if not texts:
            return []

        self._ensure_model_loaded()
        embeddings = self.model.encode(
            texts,
            batch_size=self.batch_size,
            normalize_embeddings=True,
            show_progress_bar=len(texts) > 20,
            convert_to_tensor=False,
        )
        return embeddings.tolist()

    def embed_query(self, text: str) -> list[float]:
        """嵌入查询文本，自动添加 Qwen3 instruct prompt 前缀。

        Args:
            text: 用户查询文本。

        Returns:
            2560 维归一化向量。
        """
        self._ensure_model_loaded()
        prompted = self._QUERY_PROMPT + text
        embedding = self.model.encode(
            [prompted],
            batch_size=1,
            normalize_embeddings=True,
            convert_to_tensor=False,
        )
        return embedding[0].tolist()
