import os

from flask import Flask

from config import config_map


def create_app(config_name=None):
    if config_name is None:
        config_name = os.getenv("FLASK_CONFIG", "development")

    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(config_map.get(config_name, config_map["default"]))

    # ── Initialize RAG Pipeline (延迟初始化) ──
    # 模型在首次 search() 调用时才加载，避免启动时阻塞
    from app.services.rag import RAGPipeline

    rag = RAGPipeline(app.config)
    # initialize() 延迟到首次检索时触发，不在 create_app() 中调用
    app.rag = rag

    # ── Initialize DeepSeek Agent ──
    from app.services.deepseek_agent import DeepSeekAgent

    app.deepseek_agent = DeepSeekAgent(app.config, rag)

    # Register blueprints
    from app.routes.pages import pages_bp
    from app.routes.chat import chat_bp
    from app.routes.sessions import sessions_bp

    app.register_blueprint(pages_bp)
    app.register_blueprint(chat_bp, url_prefix="/api")
    app.register_blueprint(sessions_bp, url_prefix="/api")

    # Ensure data directory exists
    os.makedirs(app.config["DATA_DIR"], exist_ok=True)

    return app
