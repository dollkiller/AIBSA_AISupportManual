"""ダブルクリック用。ローカルサーバー準備後にブラウザを開く。"""
import socket
import threading
import webbrowser

import uvicorn


if __name__ == "__main__":
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1", 8765))
        except OSError:
            sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        url = f"http://127.0.0.1:{port}/"
        print(f"Kayui: {url}    Stop: Ctrl+C", flush=True)
        server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1", port=port))

        def open_browser():
            import time
            for _ in range(300):
                if server.started:
                    webbrowser.open(url)
                    break
                time.sleep(0.1)

        threading.Thread(target=open_browser, daemon=True).start()
        server.run(sockets=[sock])
