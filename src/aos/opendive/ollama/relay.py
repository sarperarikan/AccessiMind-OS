"""Private IPv4 loopback proxy for the selected WSL user. One request per connection."""
import http.server
import os
import struct
import sys
import select

if os.getuid() < 1000:
    raise SystemExit(2)

def same_user(port):
    # Match the client end of this exact loopback connection, not the server.
    with open('/proc/net/tcp') as rows:
        for row in rows:
            cols = row.split()
            if cols[1:4] == [f'0100007F:{port:04X}', '0100007F:2CAA', '01']:
                return int(cols[7]) == os.getuid()
    return False

def read(n):
    data = sys.stdin.buffer.read(n)
    if len(data) != n:
        raise SystemExit
    return data

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path not in ('/api/tags', '/v1/models'):
            return self.send_error(404)
        self.exchange(1 if self.path == '/api/tags' else 2, b'')

    def do_POST(self):
        if self.headers.get('Origin') or self.headers.get('Sec-Fetch-Site'):
            return self.send_error(403)
        if self.path != '/v1/chat/completions':
            return self.send_error(404)
        if self.headers.get_content_type() != 'application/json':
            return self.send_error(415)
        size = self.headers.get('Content-Length', '')
        if not size.isdecimal() or len(size)>8 or not 1 <= int(size) <= 16777216:
            return self.send_error(413)
        body = self.rfile.read(int(size))
        if len(body) == int(size):
            self.exchange(3, body)

    def exchange(self, op, body):
        # Closing HTTP/1.0 connections keeps SSE framing simple. A disconnected
        # client cannot leave stale response bytes queued for the next one.
        sys.stdout.buffer.write(struct.pack('<BI', op, len(body)) + body)
        sys.stdout.buffer.flush()
        code, stream = struct.unpack('<HB', read(3))
        try:
            self.send_response(code)
            self.send_header('Content-Type', 'text/event-stream' if stream else 'application/json')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection','close')
            self.end_headers()
            connected=True
        except OSError:
            connected=False
        while True:
            size, = struct.unpack('<I', read(4))
            if not size:
                return
            chunk = read(size)
            if connected:
                try:
                    self.wfile.write(chunk)
                except OSError:
                    connected=False

class Server(http.server.HTTPServer):
    def verify_request(self, request, address):
        request.settimeout(5)
        return address[0]=='127.0.0.1' and same_user(address[1])

    def handle_error(self, request, address):
        pass

with Server(('127.0.0.1',11434), Handler) as server:
    while sys.stdin not in select.select([server,sys.stdin],[],[])[0]:
        server.handle_request()
