#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""server.py — 可选：用标准库 http.server 只读地包一层 web/ 目录。

只是静态文件服务，不执行任何脚本、不接收 POST、不调用占卜引擎。
默认监听 127.0.0.1 的随机端口，启动时打印 URL。按 Ctrl+C 结束。

用法：
  python web/server.py            # 127.0.0.1，随机端口
  python web/server.py 8765       # 指定端口
"""
import http.server
import os
import socketserver
import sys

PORT = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 0
WEB_DIR = os.path.dirname(os.path.abspath(__file__))


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def do_POST(self):  # 明确不接收写入
        self.send_error(405, "只读展示服务，不接受 POST")

    def log_message(self, fmt, *args):
        sys.stderr.write("[web] " + (fmt % args) + "\n")


def main():
    with socketserver.TCPServer(("127.0.0.1", PORT), Handler) as httpd:
        port = httpd.server_address[1]
        print("Serving %s at http://127.0.0.1:%d/ (Ctrl+C to stop)" % (WEB_DIR, port))
        sys.stdout.flush()
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nstopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
