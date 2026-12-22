"""Single local Reader connection. Only bounded ASCII commands cross to the host."""
import os
import select
import socket
import struct
import sys

server = socket.socket(socket.AF_UNIX)
server.bind('\0am-eci-output-' + str(os.getuid()))
server.listen(2)


def exchange(line):
    sys.stdout.buffer.write(line)
    sys.stdout.buffer.flush()
    reply = sys.stdin.buffer.read(1)
    if not reply:
        raise SystemExit
    return reply


while True:
    if sys.stdin in select.select([server, sys.stdin], [], [])[0]:
        break
    with server.accept()[0] as client:
        if struct.unpack('3i', client.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1] != os.getuid():
            continue
        try:
            with client.makefile('rb') as request:
                while True:
                    ready = select.select([client, sys.stdin], [], [])
                    if sys.stdin in ready[0]:
                        raise SystemExit
                    line = request.readline(4096)
                    if not line.endswith(b'\n') or not line.isascii():
                        break
                    client.sendall(exchange(line))
        except OSError:
            pass
        finally:
            exchange(b'X\n')