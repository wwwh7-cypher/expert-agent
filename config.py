import os


class BaseConfig:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-in-prod")
    DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB
    SESSION_TITLE_MAX_LENGTH = 100
    MESSAGE_MAX_LENGTH = 8000
    MAX_MESSAGES_PER_SESSION = 500
    AGENT_RESPONSE_DELAY_MS = 30
    AGENT_RESPONSE_CHUNK_SIZE = 3

    # ── DeepSeek API ──
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-v4-flash")

    # ── RAG 配置 ──
    EMBEDDING_MODEL = os.getenv(
        "EMBEDDING_MODEL",
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "Qwen3-Embedding-4B"),
    )
    VECTOR_STORE_DIR = os.path.join(DATA_DIR, "faiss_index")
    DOCUMENTS_DIR = os.path.join(DATA_DIR, "documents")
    RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))
    CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
    EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "8"))
    EMBEDDING_DEVICE = os.getenv("EMBEDDING_DEVICE", "auto")


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    TEMPLATES_AUTO_RELOAD = True


class ProductionConfig(BaseConfig):
    DEBUG = False


class TestingConfig(BaseConfig):
    TESTING = True
    DATA_DIR = "/tmp/test_data"


config_map = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
