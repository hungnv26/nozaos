#!/usr/bin/env python3
"""The CI machine's side of the conversation with a test virtual machine.

A program inside the VM reaches the machine QEMU runs on at 10.0.2.2. This
small web server listens there, on the loopback address only, and does two
things:

    GET /<name>   hands out one of the files named on the command line
    PUT /<name>   saves what the VM sends into the output folder

Usage: vm-host.py <port> <output folder> <file to hand out>...
"""
import http.server
import pathlib
import re
import sys

PORT = int(sys.argv[1])
SAVE_TO = pathlib.Path(sys.argv[2])
OFFERED = {pathlib.Path(p).name: pathlib.Path(p) for p in sys.argv[3:]}
LIMIT = 50 * 1024 * 1024


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = OFFERED.get(self.path.lstrip("/"))
        if path is None:
            self.send_error(404)
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_PUT(self):
        name = self.path.lstrip("/")
        size = int(self.headers.get("Content-Length", "0"))
        # A plain file name only, so that nothing lands outside the folder.
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", name) or size > LIMIT:
            self.send_error(400)
            return
        SAVE_TO.mkdir(parents=True, exist_ok=True)
        (SAVE_TO / name).write_bytes(self.rfile.read(size))
        self.send_response(201)
        self.end_headers()

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
