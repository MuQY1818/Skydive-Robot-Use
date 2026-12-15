"""Regression tests for discrete Panda actions and observation-only cameras."""

from types import SimpleNamespace
import tkinter as tk
import mujoco as mj
import numpy as np
from cockpit import Desk, Table, W, H, U, V, OX, OY, BUTTONS, HOTKEYS


def check():
    t = Table()
    with mj.Renderer(t.model, H, W) as m, mj.Renderer(t.model, V, U) as wrist:
        root = tk.Tk()
        root.withdraw()
        d = Desk(root, t, m, wrist)
        pending = []
        root.after = lambda ms, cb: pending.append(cb)

        def key(k):
            d.key(SimpleNamespace(keysym=k))
            while pending:
                pending.pop()()
            assert not d.busy and not d.notice, d.notice

        def click(x, y):
            d.click(SimpleNamespace(x=x, y=y))
            while pending:
                pending.pop()()

        try:
            assert set(HOTKEYS) == set("wasdqefg") and len(BUTTONS) == 8
            before = t.data.qpos.copy()
            for x, y in [
                (398, 485),
                (564, 556),
                (OX + U // 2, OY + V // 2),
                (OX + 1, OY + 1),
            ]:
                click(x, y)
            for k in "cpv":
                key(k)
            for k in ["pick", "place", "xy"]:
                d.act(k)
            assert d.n == 0 and np.array_equal(before, t.data.qpos)
            print("Image clicks and old commands inert")
            for action, (x, y, w, h, *_) in BUTTONS.items():
                click(x + w // 2, y + h // 2)
                assert not d.notice
            assert d.n == 8 and np.allclose(t.target, [0, 0.015, 0.165])
            key("r")
            assert d.n == 0
            # Reuse actual bindings and physics, omit intermediate paints for the long trace.
            d.paint = lambda: None
            for sequence, block, pad in [
                (
                    "a" * 8
                    + "w" * 3
                    + "e" * 7
                    + "f"
                    + "q" * 4
                    + "d" * 16
                    + "e" * 4
                    + "g"
                    + "q" * 5,
                    "orange",
                    "A",
                ),
                (
                    "a" * 15
                    + "s" * 8
                    + "e" * 5
                    + "f"
                    + "q" * 4
                    + "d" * 15
                    + "e" * 4
                    + "g"
                    + "q" * 4,
                    "blue",
                    "B",
                ),
            ]:
                for k in sequence:
                    key(k)
                assert t.placed(block) == pad
            assert t.placed("orange") == "A"
            print(d.n, "primitives OK, both blocks placed")
            key("r")
            for _ in range(7):
                key("e")
            assert abs(t.target[2] - 0.025) < 1e-6
            d.key(SimpleNamespace(keysym="e"))
            assert d.notice and d.n == 7
            print("Boundary OK")
        finally:
            root.destroy()


if __name__ == "__main__":
    check()
