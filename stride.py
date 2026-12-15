"""Single-axis relative jogs. The two camera surfaces never take commands."""

from contextlib import ExitStack
import math
import time
import tkinter as tk

import mujoco as mj
from cockpit import (
    Desk,
    BUTTONS,
    HOTKEYS,
    photo,
    BG,
    BOX,
    EDGE,
    TEXT,
    SOFT,
    ACCENT,
    AMBER,
)
from panda_table import Table, DIRECTIONS, DELTA, ROOT

W, H = 960, 720
U, V = 424, 228
OX, OY = W + 20, 44
RIGHT = OX + U
ROWS = ("forward", "back", "left", "right", "up", "down")
NAMES = dict(zip(ROWS, ("前", "后", "左", "右", "升", "降")))
NAMES.update(open="张开", close="闭合")
PITCH = 45
STEP_MM = round(DELTA * 1000)
# (command, step count) -> independent clickable rectangle
TILES = {
    (name, n): (OX + 66 + (n - 1) * PITCH, 388 + row * 42 + (row // 2) * 4, 41, 37)
    for row, name in enumerate(ROWS)
    for n in range(1, 9)
}
TILES.update({("open", 1): (OX, 659, 207, 45), ("close", 1): (OX + 217, 659, 207, 45)})


class JogDesk(Desk):
    tiles = TILES
    hotkeys = HOTKEYS
    canvas_size = (RIGHT + 20, H)
    title = "Panda  /  MuJoCo     ·     变步长控制"

    def __init__(self, root, t, main, wrist, log=None):
        self.prefix = None
        self.stride = 1
        self.last = ""
        self.equivalent = 0
        self.prefix_timer = None
        super().__init__(root, t, main, wrist, log, canvas_size=self.canvas_size)
        root.title(self.title)
        root.bind("<FocusOut>", lambda _: self.clear_prefix())
        self.record("interface", step_mm=STEP_MM, max_steps=8)

    def render(self):
        self.rgb = photo(self.main, self.t, "main")
        self.detail = photo(self.wrist, self.t, "wrist")

    def paint(self):
        self.render()
        c = self.canvas
        c.delete("all")
        c.create_image(0, 0, anchor="nw", image=self.rgb)
        c.create_image(OX, OY, anchor="nw", image=self.detail)
        c.create_line(W, 0, W, H, fill=EDGE)
        self.label(OX, 22, "腕部相机", 16, bold=True)
        self.label(RIGHT, 22, "上方为前   ·   桌面每格 20 mm", 13, SOFT, "e")
        self.reticle()
        c.create_rectangle(17, 16, 247, 58, fill=BG, outline=EDGE)
        self.label(32, 37, "PANDA", 16, ACCENT, bold=True)
        self.label(111, 37, "全景相机", 15)
        self.controls()

    def reticle(self):
        # Fixed table-plane ruler from camera intrinsics and robot pose only.
        # It does not measure or mark objects, and is invalid on raised surfaces.
        t = self.t
        cx, cy = OX + U // 2, OY + V // 2
        self.cross(cx, cy, 10)
        z = t.data.camera("wrist").xpos[2]
        fovy = math.radians(float(t.model.camera("wrist").fovy[0]))
        scale = V * DELTA / (2 * math.tan(fovy / 2) * max(0.01, z))
        for axis, reach in [(0, U // 2 - 7), (1, V // 2 - 7)]:
            for i in range(1, min(8, int(reach / scale)) + 1):
                size = 5 if i % 4 == 0 else 2
                for sign in (-1, 1):
                    dx = sign * round(i * scale)
                    x, y = (cx + dx, cy) if axis == 0 else (cx, cy + dx)
                    for color, width in [("#142735", 3), ("#ffffff", 1)]:
                        self.canvas.create_line(
                            x - size * axis,
                            y - size * (1 - axis),
                            x + size * axis,
                            y + size * (1 - axis),
                            fill=color,
                            width=width,
                        )

    def controls(self):
        c = self.canvas
        c.delete("controls")
        # The HUD is drawn over a fixed strip, independent of the two images.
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
            color, status = AMBER, f"已选 {self.prefix} 格，按方向键字母"
        c.create_oval(OX, 289, OX + 10, 299, fill=color, outline="")
        self.label(OX + 20, 294, status, 16, color, bold=True)
        self.label(RIGHT, 294, f"{self.n:02d} 次指令", 14, SOFT, "e")
        z = self.t.data.site("tcp").xpos[2]
        self.label(OX, 322, f"高度  {z * 1000:.0f} mm", 14, SOFT)
        self.label(
            RIGHT, 322, f"指间距  {max(0, self.t.gap()) * 1000:.0f} mm", 14, SOFT, "e"
        )
        c.create_line(OX, 343, RIGHT, 343, fill=EDGE)
        self.label(OX, 365, "点选该方向的格数", 15, bold=True)
        self.label(RIGHT, 365, "1 格 = 20 mm", 14, ACCENT, "e")
        for name in ROWS:
            _, y, _, h = TILES[name, 1]
            self.label(OX + 1, y + h / 2, NAMES[name], 16, bold=True)
            self.label(
                OX + 44, y + h / 2, BUTTONS[name][-1], 15, ACCENT, "center", True
            )
        for (name, n), (x, y, w, h) in self.tiles.items():
            active = (self.busy, self.stride) == (name, n)
            grip = name in ("open", "close")
            fill = BOX if n <= 4 else "#263d50"
            ink = TEXT
            if self.prefix == n and not grip:
                fill = "#105e5a"
            if active:
                fill, ink = AMBER, BG
            c.create_rectangle(x, y, x + w, y + h, fill=fill, outline=EDGE)
            if grip:
                self.label(x + 19, y + h / 2, NAMES[name], 17, ink, bold=True)
                self.label(
                    x + w - 20,
                    y + h / 2,
                    BUTTONS[name][-1],
                    15,
                    ink if active else ACCENT,
                    "e",
                    True,
                )
            else:
                self.label(x + w / 2, y + h / 2, str(n), 16, ink, "center", True)
        for item in set(c.find_all()) - old:
            c.addtag_withtag("hud", item)

    @staticmethod
    def describe(action, n):
        if action in DIRECTIONS:
            return f"{NAMES[action]} {n} 格  /  {n * STEP_MM} mm"
        return NAMES[action]

    def clear_prefix(self):
        if self.prefix_timer is not None:
            self.root.after_cancel(self.prefix_timer)
            self.prefix_timer = None
        if self.prefix is not None:
            self.prefix = None
            self.controls()

    def click(self, e):
        for (name, n), (x, y, w, h) in self.tiles.items():
            if x <= e.x < x + w and y <= e.y < y + h:
                self.clear_prefix()
                self.act(name, n)
                return

    def key(self, e):
        k = e.keysym.lower()
        if self.busy:
            self.record(
                "ignored_busy",
                key=k if k in self.hotkeys or k in tuple("12345678") else "other",
            )
            return
        if k in tuple("12345678"):
            self.clear_prefix()
            self.notice = ""
            self.prefix = int(k)
            self.prefix_timer = self.root.after(3000, self.clear_prefix)
            self.controls()
            return
        n = self.prefix or 1
        self.clear_prefix()
        if k == "r":
            self.last = ""
            self.equivalent = 0
            super().key(e)
        elif k in self.hotkeys:
            name = self.hotkeys[k]
            self.act(name, 1 if name in ("open", "close") else n)

    def act(self, action, n=1):
        if action not in self.hotkeys.values():
            return
        if self.busy:
            self.record("ignored_busy", name=action, steps=n)
            return
        self.notice = ""
        self.busy = action
        self.stride = n
        self.record("command", name=action, steps=n)
        self.frames = self.t.motion(action, n)
        self.tick()

    def outcome(self):
        return {"placed": {n: self.t.placed(n) for n in ("orange", "blue")}}

    def tick(self):
        start = time.monotonic()
        try:
            for _ in range(3):
                next(self.frames)
        except StopIteration:
            self.n += 1
            self.equivalent += self.stride
            self.last = self.describe(self.busy, self.stride)
            self.record(
                "complete",
                name=self.busy,
                steps=self.stride,
                equivalent=self.equivalent,
                gap=self.t.gap(),
                contact=self.t.contact(),
                **self.outcome(),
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
        external = stack.enter_context(mj.Renderer(t.model, H, W))
        wrist = stack.enter_context(mj.Renderer(t.model, V, U))
        log = stack.enter_context(
            (folder / f"stride-{time.time_ns()}.jsonl").open("x", encoding="utf-8")
        )
        root = tk.Tk()
        JogDesk(root, t, external, wrist, log)
        root.mainloop()


if __name__ == "__main__":
    main()
