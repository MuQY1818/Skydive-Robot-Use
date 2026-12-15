"""Panda visual control. Only pixels and gripper proprioception reach the UI."""

import time
import json
import tkinter as tk
from contextlib import ExitStack

import mujoco as mj

from panda_table import Table, ROOT, DELTA

W, H = 1008, 704
SIDE = 356
U, V = 316, 236
OX, OY = W + 20, 52
BG, BOX, EDGE = "#111b26", "#213041", "#35485a"
TEXT, SOFT, ACCENT, AMBER = "#f4f8fb", "#afc1d1", "#66ebca", "#ffbf67"
# Only these eight controls can send a command to the robot.
BUTTONS = {
    "forward": (OX + 108, 389, 100, 51, "前", "W"),
    "left": (OX, 448, 100, 51, "左", "A"),
    "back": (OX + 108, 448, 100, 51, "后", "S"),
    "right": (OX + 216, 448, 100, 51, "右", "D"),
    "up": (OX, 518, 152, 54, "上升", "Q"),
    "down": (OX + 164, 518, 152, 54, "下降", "E"),
    "open": (OX, 587, 152, 54, "张开", "G"),
    "close": (OX + 164, 587, 152, 54, "闭合", "F"),
}
HOTKEYS = {rect[-1].lower(): name for name, rect in BUTTONS.items()}


def photo(renderer, t, cam):
    renderer.update_scene(t.data, camera=cam)
    buf = renderer.render()
    h, w = buf.shape[:2]
    return tk.PhotoImage(
        data=f"P6\n{w} {h}\n255\n".encode() + buf.tobytes(), format="PPM"
    )


class Desk:
    def __init__(self, root, t, main, wrist, log=None, canvas_size=(W + SIDE, H)):
        self.t, self.root, self.main, self.wrist, self.log = t, root, main, wrist, log
        self.cam = "main"
        self.busy = None
        self.notice = ""
        self.n = 0
        self.canvas = tk.Canvas(
            root,
            width=canvas_size[0],
            height=canvas_size[1],
            highlightthickness=0,
            bg=BG,
        )
        self.canvas.pack()
        self.canvas.bind("<Button-1>", self.click)
        root.bind("<KeyPress>", self.key)
        root.resizable(False, False)
        root.title("Panda   /   MuJoCo     ·     八动作控制")
        self.paint()
        self.record("start")

    def record(self, event, **fields):
        if self.log:
            row = dict(
                event=event,
                wall=time.time(),
                sim=self.t.data.time,
                action=self.n,
                camera=self.cam,
                **fields,
            )
            print(json.dumps(row, ensure_ascii=False), file=self.log, flush=True)

    def label(self, x, y, label, size=15, color=TEXT, anchor="w", bold=False):
        self.canvas.create_text(
            x,
            y,
            text=label,
            anchor=anchor,
            fill=color,
            font=("PingFang SC", -size, "bold" if bold else "normal"),
        )

    def cross(self, x, y, r):
        for dx, dy in [(0, 1), (1, 0), (-1, 0), (0, -1)]:
            for color, width in [("#102436", 4), ("#ffffff", 2)]:
                self.canvas.create_line(
                    x + dx * 4,
                    y + dy * 4,
                    x + dx * r,
                    y + dy * r,
                    fill=color,
                    width=width,
                )

    def paint(self):
        t, c = self.t, self.canvas
        self.rgb = photo(self.main, t, self.cam)
        self.detail = photo(self.wrist, t, "wrist")
        c.delete("all")
        c.create_image(0, 0, anchor="nw", image=self.rgb)
        c.create_image(OX, OY, anchor="nw", image=self.detail)
        c.create_line(W, 0, W, H, fill=EDGE)
        self.cross(OX + U // 2, OY + V // 2, 12)
        c.create_rectangle(16, 16, 238, 58, fill=BG, outline=EDGE)
        self.label(30, 37, "PANDA", 16, ACCENT, bold=True)
        self.label(109, 37, "全景相机", 15)
        self.label(OX, 26, "腕部相机", 16, bold=True)
        self.label(OX + U, 26, "画面上方为前", 14, SOFT, "e")
        status = "就绪"
        color = ACCENT
        if self.busy:
            status = "执行中  ·  " + BUTTONS[self.busy][4]
            color = AMBER
        elif self.notice:
            status = self.notice
            color = AMBER
        c.create_oval(OX, 307, OX + 10, 317, fill=color, outline="")
        self.label(OX + 21, 312, status, 16, color, bold=True)
        self.label(OX + U, 312, f"动作  {self.n:03d}", 14, SOFT, "e")
        self.label(
            OX, 342, f"高度  {t.data.site('tcp').xpos[2] * 1000:.0f} mm", 14, SOFT
        )
        self.label(
            OX + U, 342, f"指间距  {max(0, t.gap()) * 1000:.0f} mm", 14, SOFT, "e"
        )
        c.create_line(OX, 365, OX + U, 365, fill=EDGE)
        for key, (x, y, w, h, label, k) in BUTTONS.items():
            fill, fg, key_color = BOX, TEXT, ACCENT
            if self.busy == key:
                fill, fg, key_color = AMBER, BG, BG
            c.create_rectangle(x, y, x + w, y + h, fill=fill, outline=EDGE)
            self.label(x + 17, y + h / 2, label, 17, fg, bold=True)
            self.label(x + w - 17, y + h / 2, k, 16, key_color, "e", True)
        self.label(OX, 672, f"步长  {DELTA * 1000:.0f} mm", 14, SOFT)
        self.label(OX + U, 672, "R   重置场景", 14, SOFT, "e")

    def click(self, e):
        for action, (x, y, w, h, *_) in BUTTONS.items():
            if x <= e.x < x + w and y <= e.y < y + h:
                self.act(action)
                return

    def key(self, e):
        k = e.keysym.lower()
        if k == "r" and not self.busy:
            self.t.reset()
            self.n = 0
            self.notice = ""
            self.record("reset")
            self.paint()
        elif k in HOTKEYS:
            self.act(HOTKEYS[k])

    def act(self, action):
        if action not in BUTTONS:
            return
        if self.busy:
            self.record("ignored_busy", name=action)
            return
        self.notice = ""
        self.record("command", name=action)
        self.busy = action
        self.frames = self.t.motion(action)
        self.tick()

    def tick(self):
        start = time.monotonic()
        try:
            for _ in range(3):
                next(self.frames)
        except StopIteration:
            self.n += 1
            self.record(
                "complete",
                name=self.busy,
                gap=self.t.gap(),
                contact=self.t.contact(),
                placed={n: self.t.placed(n) for n in ("orange", "blue")},
            )
            self.busy = None
        except ValueError as e:
            self.notice = str(e)
            self.record("rejected", reason=self.notice)
            self.busy = None
        self.paint()
        if self.busy:
            self.root.after(
                max(1, round(34 - 1000 * (time.monotonic() - start))), self.tick
            )


def main():
    t = Table()
    folder = ROOT / "runs"
    folder.mkdir(exist_ok=True)
    with ExitStack() as stack:
        main = stack.enter_context(mj.Renderer(t.model, H, W))
        wrist = stack.enter_context(mj.Renderer(t.model, V, U))
        log = stack.enter_context(
            (folder / f"primitive-{time.time_ns()}.jsonl").open("x", encoding="utf-8")
        )
        root = tk.Tk()
        Desk(root, t, main, wrist, log)
        root.mainloop()


if __name__ == "__main__":
    main()
