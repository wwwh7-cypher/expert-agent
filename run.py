"""Entry point for the Expert Knowledge Agent application."""
import os

from dotenv import load_dotenv

load_dotenv()


def create_flask_app():
    """延迟创建 Flask app，避免模块导入时加载重型 embedding 模型。

    将 import 和 create_app() 封装在函数内，
    确保重型模型只在服务进程启动时加载一次。
    """
    from app import create_app

    config_name = os.getenv("FLASK_CONFIG", "development")
    return create_app(config_name)


if __name__ == "__main__":
    app = create_flask_app()
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", 5000)),
        debug=app.config.get("DEBUG", True),
        threaded=True,
        use_reloader=False,  # 关键：避免 8GB embedding 模型被加载两次导致 OOM 崩溃
    )
