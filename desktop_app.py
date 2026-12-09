import os
import threading

import webview
from werkzeug.serving import make_server

from app import app


def main():
    os.environ.setdefault("CODEGEN_API_BASE_URL", "http://localhost:11434/v1")
    os.environ.setdefault("CODEGEN_MODEL", "qwen2.5-coder:3b")

    server = make_server("127.0.0.1", 0, app, threaded=True)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    window = webview.create_window(
        "CodeCraft — AI Code Generator",
        f"http://127.0.0.1:{server.server_port}",
        width=1100,
        height=800,
        min_size=(720, 600),
    )
    try:
        webview.start()
    finally:
        server.shutdown()
        server_thread.join(timeout=3)


if __name__ == "__main__":
    main()
