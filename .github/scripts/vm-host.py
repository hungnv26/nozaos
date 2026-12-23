#!/usr/bin/env python3
"""The CI machine's side of the conversation with a test virtual machine.

A program inside the VM reaches the machine QEMU runs on at 10.0.2.2. This
small web server listens there, on the loopback address only, and does three
things:

    GET /<name>   hands out one of the files named on the command line
    PUT /<name>   saves what the VM sends into the output folder

    GET  /v1/models             it is also a stand-in for a model service,
    POST /v1/chat/completions   so that the VM's assistant has something to
                                talk to: no key, no network, no graphics card

The stand-in model is not written here. It is tests/ai/standin.py, found from
this script's own place in the repo, so the VM gets exactly the canned
answers the AI core's unit tests are written against (see that file for what
it answers to what). Inside the VM its address is http://10.0.2.2:<port>/v1,
the models are "stand-in" and "other", and no key is needed unless
STANDIN_KEY is set in this script's environment.

Usage: vm-host.py <port> <output folder> <file to hand out>...
"""
import http.server
import os
import pathlib
import re
import sys

PORT = int(sys.argv[1])
SAVE_TO = pathlib.Path(sys.argv[2])
OFFERED = {pathlib.Path(p).name: pathlib.Path(p) for p in sys.argv[3:]}
LIMIT = 50 * 1024 * 1024

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests" / "ai"))
try:
    import standin
except ImportError as error:
    # Handing out the checks and taking results back does not need the
    # model, so those go on. The VM's AI checks then get a 404 and fail by
    # name, with this line in the log to say why.
    print(f"vm-host: no stand-in model, {REPO}/tests/ai/standin.py could not be loaded: {error}", file=sys.stderr)
    MODEL = None
else:
    MODEL = standin.Model(key=os.environ.get("STANDIN_KEY", ""))


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        # The model's addresses have a "/" in them and the files' names have
        # none, so neither can stand in the other's way.
        if MODEL is not None and MODEL.handle_get(self):
            return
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

    def do_POST(self):
        # Only the model takes a POST.
        if MODEL is not None and MODEL.handle_post(self):
            return
        # Read what was sent before refusing it: an answer followed by closing
        # a connection with unread data can reach the sender as a reset.
        size = int(self.headers.get("Content-Length", "0"))
        if 0 < size <= LIMIT:
            self.rfile.read(size)
        self.send_error(404)

    def log_message(self, *args):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
