"""Visual teleoperation for the hinged microwave. Only relative single-axis jogs."""

from contextlib import ExitStack
import math
import time
import tkinter as tk

import mujoco as mj

from cockpit import ACCENT, AMBER, BG, BOX, EDGE, SOFT, TEXT, HOTKEYS, photo
from panda_table import ROOT, Table, DIRECTIONS
from stride import JogDesk, ROWS, NAMES, STEP_MM, OX, RIGHT, W, U

H, MAIN_H, V = 814, 550, 200
AUX_H = 236
ROTATIONS = ("tilt", "untilt", "ccw", "cw")
LABELS = dict(NAMES, tilt="抬腕", untilt="压腕", ccw="左转", cw="右转")
KEYS = dict(HOTKEYS, i="tilt", k="untilt", j="ccw", l="cw")
LETTERS = {value: key.upper() for key, value in KEYS.items()}
TILES = {
    (name, n): (OX + 66 + (n - 1) * 45, 339 + row * 38, 41, 34)
    for row, name in enumerate(ROWS)
    for n in range(1, 9)
}
TILES.update(
    {
        (name, n): (OX + 66 + col * 60, 601 + row * 38, 56, 34)
        for row, name in enumerate(ROTATIONS)
        for col, n in enumerate(range(1, 7))
    }
)
TILES.update({("open", 1): (OX, 760, 207, 42), ("close", 1): (OX + 217, 760, 207, 42)})


class MicrowaveDesk(JogDesk):
    tiles, hotkeys = TILES, KEYS
    canvas_size = RIGHT + 20, H
    title = "Panda   /   MuJoCo     ·     微波炉"

    def __init__(self, root, t, main, wrist, aux, log=None):
        self.aux = aux
        super().__init__(root, t, main, wrist, log)
        self.record("rotation", step_deg=15)

    def paint(self):
        self.render()
        self.top = photo(self.aux, self.t, "top")
        self.side = photo(self.aux, self.t, "side")
        c = self.canvas
        c.delete("all")
        for x, y, picture in [
            (0, 0, self.rgb),
            (0, H - AUX_H, self.top),
            (W // 2, H - AUX_H, self.side),
            (OX, 36, self.detail),
        ]:
            c.create_image(x, y, anchor="nw", image=picture)
        c.create_rectangle(16, 16, 227, 54, fill=BG, outline=EDGE)
        self.label(30, 35, "PANDA", 16, ACCENT, bold=True)
        self.label(109, 35, "全景相机", 15)
        self.label(15, MAIN_H + 14, "俯视   ↑ 前     → 右", 14, bold=True)
        self.label(W // 2 + 15, MAIN_H + 14, "右侧视角   ↑ 升     → 前", 14, bold=True)
        self.label(W - 15, MAIN_H + 14, "R   重置", 13, SOFT, "e")
        c.create_line(W // 2, MAIN_H, W // 2, H, fill=EDGE, width=2)
        c.create_line(W, 0, W, H, fill=EDGE, width=2)
        self.label(OX, 18, "腕部相机", 16, bold=True)
        self.label(RIGHT, 18, "十字为指尖中心线", 13, SOFT, "e")
        self.cross(OX + U // 2, 36 + V // 2, 11)
        self.controls()

    @staticmethod
    def describe(action, n):
        if action in DIRECTIONS:
            return f"{LABELS[action]} {n} 格  /  {n * STEP_MM} mm"
        if action in ROTATIONS:
            return f"{LABELS[action]} {15 * n}°"
        return LABELS[action]

    def outcome(self):
        pitch, yaw = self.t.wrist_angles()
        return dict(
            pitch=float(pitch),
            yaw=float(yaw),
            door_deg=math.degrees(self.t.data.joint("hinge").qpos[0]),
        )

    def controls(self):
        c = self.canvas
        c.delete("hud")
        old = set(c.find_all())
        color = ACCENT
        status = "就绪" + ("   ·   " + self.last if self.last else "")
        if self.busy:
            color, status = (
                AMBER,
                "执行中   ·   " + self.describe(self.busy, self.stride),
            )
        elif self.notice:
            color, status = AMBER, self.notice
        elif self.prefix:
            color, status = AMBER, f"已选 {self.prefix} 步，按方向字母"
        c.create_oval(OX, 251, OX + 10, 261, fill=color, outline="")
        self.label(OX + 19, 256, status, 16, color, bold=True)
        self.label(RIGHT, 256, f"{self.n:02d} 次指令", 14, SOFT, "e")
        pitch, yaw = map(round, self.t.wrist_angles())
        z = round(self.t.data.site("tcp").xpos[2] * 1000)
        gap = max(0, round(self.t.gap() * 1000))
        turn = "0°" if not yaw else f"{'左' if yaw > 0 else '右'} {abs(yaw)}°"
        self.label(OX, 284, f"高度 {z} mm     指间距 {gap} mm", 14, SOFT)
        self.label(RIGHT, 284, f"俯仰 {pitch}°     偏航 {turn}", 14, SOFT, "e")
        c.create_line(OX, 303, RIGHT, 303, fill=EDGE)
        self.label(OX, 321, "平移格数", 15, bold=True)
        self.label(RIGHT, 321, f"方向固定   ·   1 格 = {STEP_MM} mm", 14, ACCENT, "e")
        self.label(OX, 583, "相对旋转", 15, bold=True)
        self.label(
            RIGHT, 583, "0° 朝下   ·   90° 水平   ·   左右按俯视", 13, ACCENT, "e"
        )
        for name in ROWS + ROTATIONS:
            _, y, _, h = TILES[name, 1]
            self.label(OX, y + h / 2, LABELS[name], 15, bold=True)
            self.label(OX + 46, y + h / 2, LETTERS[name], 14, ACCENT, "center", True)
        for (name, n), (x, y, w, h) in TILES.items():
            active = (self.busy, self.stride) == (name, n)
            grip = name in ("open", "close")
            fill = BOX if n <= 4 else "#273f52"
            if name in ROTATIONS:
                fill = "#203c47"
            if self.prefix == n and not grip:
                fill = "#105e5a"
            ink = TEXT
            if active:
                fill, ink = AMBER, BG
            c.create_rectangle(x, y, x + w, y + h, fill=fill, outline=EDGE)
            if grip:
                self.label(x + 19, y + h / 2, LABELS[name], 17, ink, bold=True)
                self.label(
                    x + w - 20,
                    y + h / 2,
                    LETTERS[name],
                    15,
                    ink if active else ACCENT,
                    "e",
                    True,
                )
            else:
                text = f"{15 * n}°" if name in ROTATIONS else str(n)
                self.label(x + w / 2, y + h / 2, text, 15, ink, "center", True)
        for item in set(c.find_all()) - old:
            c.addtag_withtag("hud", item)


def main():
    t = Table(cabinet=True)
    folder = ROOT / "runs"
    folder.mkdir(exist_ok=True)
    with ExitStack() as stack:
        external = stack.enter_context(mj.Renderer(t.model, MAIN_H, W))
        wrist = stack.enter_context(mj.Renderer(t.model, V, U))
        aux = stack.enter_context(mj.Renderer(t.model, AUX_H, W // 2))
        log = stack.enter_context(
            (folder / f"microwave-{time.time_ns()}.jsonl").open("x", encoding="utf-8")
        )
        root = tk.Tk()
        root.geometry("+40+60")
        MicrowaveDesk(root, t, external, wrist, aux, log)
        root.mainloop()


if __name__ == "__main__":
    main()
