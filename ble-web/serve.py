#!/usr/bin/env python3
"""Static server for ble-web + append-only session log.

POST /log  -> append body to session.log (one line per request)
GET  /...  -> static files from this directory
"""
import http.server
import socketserver
import pathlib
import os

HERE = pathlib.Path(__file__).parent
os.chdir(HERE)
LOGFILE = HERE / 'session.log'


class Handler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path in ('/log', '/log/'):
            n = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(n)
            with open(LOGFILE, 'ab') as f:
                f.write(body + b'\n')
            self.send_response(200)
            self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, *args):
        pass  # keep stdout clean


socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(('127.0.0.1', 8090), Handler) as httpd:
    print('serving', HERE, 'on http://127.0.0.1:8090  (log ->', LOGFILE, ')', flush=True)
    httpd.serve_forever()
