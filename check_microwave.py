"""Offline UI regression. The fixed input trace is never loaded by the simulator."""

from contextlib import ExitStack
from types import SimpleNamespace
import tkinter as tk
import math
import mujoco as mj
import numpy as np

from microwave import MicrowaveDesk, TILES, W, MAIN_H, V, U, AUX_H
from panda_table import Table


def handle_contacts(t):
    handle = t.model.geom("handle").id
    return {
        t.model.body(t.model.geom_bodyid[g]).name
        for c in t.data.contact
        if c.dist <= 0 and handle in c.geom
        for g in c.geom
        if g != handle
    }


def check(root, t, ui):
    def key(k):
        ui.key(SimpleNamespace(keysym=k))
        while ui.busy:
            root.update()

    def press(name, n=1, blocked=False):
        x, y, w, h = TILES[name, n]
        ui.click(SimpleNamespace(x=x + w // 2, y=y + h // 2))
        while ui.busy:
            root.update()
        assert bool(ui.notice) == blocked, (name, n, ui.notice)

    def angle():
        return math.degrees(t.data.joint("hinge").qpos[0])

    initial = t.data.qpos.copy()
    for x, y in [(400, 450), (100, 700), (680, 700), (1150, 95)]:
        ui.click(SimpleNamespace(x=x, y=y))
    assert np.array_equal(initial, t.data.qpos) and ui.n == 0
    press("untilt", blocked=True)
    assert np.array_equal(initial, t.data.qpos)
    key("r")
    press("right", 3)
    press("forward", 8)
    press("down", 5, blocked=True)
    press("close")
    assert not handle_contacts(t)
    press("back", 4)
    print("Vertical approach", angle())
    assert abs(angle()) < 1
    key("r")
    assert np.array_equal(initial, t.data.qpos)
    key("6")
    key("i")
    assert abs(t.wrist_angles()[0] - 90) < 1
    press("down", 5)
    press("right", 3)
    press("forward", 8)
    press("close")
    assert handle_contacts(t) == {"left_finger", "right_finger"}
    print("Horizontal approach", handle_contacts(t), round(1000 * t.gap(), 1), "mm")
    for dy, dx in [(-2, 1), (-2, 2), (-1, 2), (-1, 3), (0, 3), (1, 2)]:
        press("cw")
        if dy:
            press("back" if dy < 0 else "forward", abs(dy))
        press("left", dx)
    assert angle() > 85 and len(handle_contacts(t)) == 2
    press("open")
    press("left", 2)
    t.step(1000)
    print("Released", angle(), "deg", ui.n, "commands")
    assert angle() > 85 and not handle_contacts(t) and t.contact() == 0
    key("r")
    assert np.array_equal(initial, t.data.qpos) and ui.n == 0
    print("PASS")


if __name__ == "__main__":
    t = Table(cabinet=True)
    with ExitStack() as stack:
        main = stack.enter_context(mj.Renderer(t.model, MAIN_H, W))
        wrist = stack.enter_context(mj.Renderer(t.model, V, U))
        aux = stack.enter_context(mj.Renderer(t.model, AUX_H, W // 2))
        root = tk.Tk()
        root.withdraw()
        stack.callback(root.destroy)
        check(root, t, MicrowaveDesk(root, t, main, wrist, aux))
