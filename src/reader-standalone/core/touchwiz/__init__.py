# SPDX-License-Identifier: GPL-2.0-or-later
_controller = None


def active():
    return () if _controller is None else (_controller,)


def initialize():
    global _controller
    if _controller is None:
        from .controller import TouchWiz
        _controller = TouchWiz()


def terminate():
    global _controller
    instance, _controller = _controller, None
    if instance is not None:
        instance.terminate()
