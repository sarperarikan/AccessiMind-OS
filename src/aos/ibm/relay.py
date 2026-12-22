"""Reader requests stay local to the WSL account and its Windows host."""
import os
import select
import socket
import struct
import sys

server = socket.socket(socket.AF_UNIX)
server.bind('\0am-eci-' + str(os.getuid()))
server.listen(4)
stream = sys.stdin.buffer
while True:
    ready = select.select([server, stream], [], [])[0]
    if stream in ready:
        break
    with server.accept()[0] as client:
        if struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1] != os.getuid():
            continue
        client.settimeout(2)
        try:
            with client.makefile('rb') as request:
                data = request.readline(4096)
            if not data.endswith(b'\n') or not data.isascii():
                continue
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()
            header = stream.read(4)
            length, = struct.unpack('<I', header)
            pcm = stream.read(length)
            if len(pcm) != length:
                break
            client.sendall(header + pcm)
        except OSError:
            pass