#!/usr/bin/env python3
"""
离线 FAISS 索引构建脚本

不依赖 Flask 启动，直接调用 RAG 组件完成：
  文档加载 → 切分 → 向量化 → FAISS 索引持久化

用法:
    python scripts/build_index.py           # 首次构建（已有索引则跳过）
    python scripts/build_index.py --force   # 强制重建
    python scripts/build_index.py --documents-dir /path/to/docs  # 指定文档目录

环境变量（与 .env 一致）:
    EMBEDDING_MODEL, EMBEDDING_DEVICE, EMBEDDING_BATCH_SIZE,
    VECTOR_STORE_DIR, DOCUMENTS_DIR, CHUNK_SIZE, CHUNK_OVERLAP
"""

import argparse
import os
import sys
import time

# 确保项目根目录在 sys.path 中，从而可以 import app.services.rag
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from app.services.rag.embeddings import LocalEmbeddings
from app.services.rag.document_loader import DocumentLoader
from app.services.rag.text_splitter import DocumentSplitter
from app.services.rag.vector_store import VectorStoreManager


def resolve_path(path: str) -> str:
    """将相对路径解析为相对于项目根目录的绝对路径。"""
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if os.path.isabs(path):
        return path
    return os.path.join(root, path)


def main():
    parser = argparse.ArgumentParser(
        description="离线预构建 FAISS 向量索引"
    )
    parser.add_argument(
        "--force", action="store_true",
        help="即使已有索引也强制重建"
    )
    parser.add_argument(
        "--documents-dir", default=None,
        help="覆盖 DOCUMENTS_DIR 配置"
    )
    parser.add_argument(
        "--vector-store-dir", default=None,
        help="覆盖 VECTOR_STORE_DIR 配置"
    )
    args = parser.parse_args()

    # ── 从环境变量读取配置，默认值与 config.py 保持一致 ──
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    embedding_model = os.getenv(
        "EMBEDDING_MODEL",
        os.path.join(project_root, "Qwen3-Embedding-4B"),
    )
    embedding_device = os.getenv("EMBEDDING_DEVICE", "auto")
    embedding_batch_size = int(os.getenv("EMBEDDING_BATCH_SIZE", "8"))
    vector_store_dir = args.vector_store_dir or os.getenv(
        "VECTOR_STORE_DIR",
        os.path.join(project_root, "data", "faiss_index"),
    )
    documents_dir = args.documents_dir or os.getenv(
        "DOCUMENTS_DIR",
        os.path.join(project_root, "data", "documents"),
    )
    chunk_size = int(os.getenv("CHUNK_SIZE", "500"))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "50"))

    # ── 解析路径 ──
    documents_dir = resolve_path(documents_dir)
    vector_store_dir = resolve_path(vector_store_dir)

    # ── 检查是否已有索引 ──
    index_path = os.path.join(vector_store_dir, "index.faiss")
    if os.path.exists(index_path) and not args.force:
        print(f"[build_index] 索引已存在: {index_path}")
        print("[build_index] 使用 --force 可强制重建。退出。")
        return 0

    # ── 加载 embedding 模型 ──
    print(f"[build_index] 设备: {embedding_device}")
    print(f"[build_index] 模型: {embedding_model}")
    t0 = time.time()

    embeddings = LocalEmbeddings(
        model_path=embedding_model,
        batch_size=embedding_batch_size,
        device=embedding_device,
    )
    print(f"[build_index] 模型加载完成，耗时 {time.time() - t0:.1f}s")

    # ── 加载文档 ──
    loader = DocumentLoader()
    docs = loader.load(documents_dir)
    if not docs:
        print("[build_index] 未找到文档，退出。")
        return 1

    # ── 切分 ──
    splitter = DocumentSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    chunks = splitter.split(docs)

    # ── 构建 FAISS 索引 ──
    print(f"[build_index] 开始构建 FAISS 索引，共 {len(chunks)} 个片段...")
    t1 = time.time()

    vs = VectorStoreManager(embeddings, vector_store_dir)
    vs.build_from_documents(chunks)

    elapsed = time.time() - t1
    print(f"[build_index] 索引构建完成，耗时 {elapsed:.1f}s "
          f"({len(chunks) / elapsed:.1f} chunks/s)")
    print(f"[build_index] 向量总数: {vs.store.index.ntotal}")
    print(f"[build_index] 已保存到: {vector_store_dir}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
