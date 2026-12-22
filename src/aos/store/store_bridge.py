"""One unprivileged connection pending explicit approval in the Windows panel."""
import os, secrets, socket, struct, re
from pathlib import Path

class StoreBridge:
    pending = None
    def __init__(self, directory):
        self.path = Path(directory)/'store.sock'
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.path.parent.is_symlink() or self.path.parent.stat().st_uid!=os.getuid():
            raise PermissionError(directory)
        self.path.unlink(missing_ok=True)
        self.listener = socket.socket(socket.AF_UNIX)
        self.listener.bind(str(self.path))
        self.path.chmod(0o600)
        self.listener.listen(2)

    def accept(self):
        peer, _ = self.listener.accept()
        peer.setblocking(False)
        if self.pending or struct.unpack('3i',peer.getsockopt(socket.SOL_SOCKET,socket.SO_PEERCRED,12))[1]!=os.getuid():
            try:
                peer.send(b'busy')
            except OSError:
                pass
            peer.close()
            return
        self.pending=peer
        self.token=secrets.token_hex(12)
        return peer

    def request(self):
        try:
            msg=self.pending.recv(512).decode('ascii')
            action, pkg=msg.split(' ')
            regular = action in ('install','remove','refresh') and re.fullmatch(r'[a-z0-9][a-z0-9.+-]{1,127}',pkg)
            local = action=='local' and re.fullmatch(r'[a-z0-9][a-z0-9.+-]{1,127}:[0-9a-f]{64}:[0-9a-f]{32}',pkg)
            if regular or local:
                return f'STORE {self.token} {action} {pkg}'
        except (ValueError,OSError):
            pass
        self.finish('failed')

    def finish(self, status):
        if self.pending:
            try:
                self.pending.send(status.encode('ascii'))
            except OSError:
                pass
            self.pending.close()
            self.pending=None

    def reply(self, line):
        if self.pending:
            for result in ('ok','cancel','failed','busy'):
                if line==f'store-result {self.token} {result}':
                    self.finish(result)
                    break
    def close(self):
        self.finish('failed')
        self.listener.close()
        self.path.unlink(missing_ok=True)
