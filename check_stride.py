"""GUI regression using a fixed sequence of relative commands, without run logs."""

from types import SimpleNamespace
import tkinter as tk
import mujoco as mj
import numpy as np
import stride
from panda_table import Table


def send(ui, action, n):
    x, y, w, h = stride.TILES[action, n]
    ui.click(SimpleNamespace(x=x + w // 2, y=y + h // 2))


def check(ui, root, t):
    before = t.data.qpos.copy()
    for x, y in [(400, 480), (1100, 133)]:
        ui.click(SimpleNamespace(x=x, y=y))

    def key(k):
        ui.key(SimpleNamespace(keysym=k))

    for k in "cpv":
        key(k)
    assert ui.n == 0 and np.array_equal(before, t.data.qpos)
    for k in ("8", "d"):
        key(k)
    while ui.busy:
        root.update()
    assert ui.n == 1 and np.allclose(t.target, [0.16, 0.015, 0.165])
    key("a")
    while ui.busy:
        root.update()
    assert np.allclose(t.target, [0.14, 0.015, 0.165])
    key("r")
    send(ui, "down", 8)
    assert ui.notice and np.array_equal(before, t.data.qpos)
    key("r")
    print(
        "image, old shortcuts, prefix, single-step fallback and limits OK", flush=True
    )


def replay():
    t = Table()
    with (
        mj.Renderer(t.model, stride.H, stride.W) as main,
        mj.Renderer(t.model, stride.V, stride.U) as wrist,
    ):
        root = tk.Tk()
        root.withdraw()
        try:
            ui = stride.JogDesk(root, t, main, wrist)
            check(ui, root, t)
            for block, pad, moves in [
                ("orange", "A", "8a 3w 7e f 4q 8d 8d 4e g 5q"),
                ("blue", "B", "8a 7a 8s 5e f 4q 8d 7d 4e g 4q"),
            ]:
                for move in moves.split():
                    send(ui, stride.HOTKEYS[move[-1]], int(move[:-1] or "1"))
                    while ui.busy:
                        root.update()
                    assert not ui.notice, (move, ui.notice)
                assert t.placed(block) == pad, block
            assert t.placed("orange") == "A"
            print(ui.n, "commands, both blocks placed")
        finally:
            root.destroy()


if __name__ == "__main__":
    replay()
