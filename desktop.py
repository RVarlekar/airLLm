"""Desktop wrapper for the local AirLLM web UI. Requires pywebview."""
import os
import threading
import time
import webbrowser

import webview
from werkzeug.serving import make_server
from app import app, start_model_loading


class LocalServer(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.server = make_server("127.0.0.1", int(os.environ.get("AIRLLM_PORT", "7860")), app, threaded=True)

    def run(self):
        self.server.serve_forever()

    def stop(self):
        self.server.shutdown()


if __name__ == "__main__":
    start_model_loading()
    server = LocalServer()
    server.start()
    time.sleep(0.5)
    try:
        webview.create_window(
            "AirLLM Local Chat",
            "http://127.0.0.1:7860",
            width=1180,
            height=820,
            min_size=(800, 600),
        )
        webview.start()
    finally:
        server.stop()
