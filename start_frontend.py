#!/usr/bin/env python3
"""
Simple HTTP Server for Frontend
Run this to serve frontend files
"""
import http.server
import socketserver
import os
import sys

PORT = 3000
FRONTEND_DIR = "frontend/dist"

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()

    def translate_path(self, path):
        path = super().translate_path(path)
        rel = os.path.relpath(path, os.getcwd())
        return os.path.join(FRONTEND_DIR, rel)

def main():
    os.chdir('.')
    
    with socketserver.TCPServer(("", PORT), MyHTTPRequestHandler) as httpd:
        print(f"🚀 Frontend Server Running at http://localhost:{PORT}")
        print(f"📂 Serving files from: {FRONTEND_DIR}")
        print(f"\n🔗 Access the app at: http://localhost:{PORT}/index.html")
        print(f"\n⚠️ Make sure backend is running at http://localhost:8000")
        print("\nPress Ctrl+C to stop the server")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 Server stopped")
            httpd.shutdown()

if __name__ == "__main__":
    main()