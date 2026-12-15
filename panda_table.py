"""MuJoCo Menagerie Panda with a Cartesian jog controller.
Source https://github.com/google-deepmind/mujoco_menagerie/tree/main/franka_emika_panda
"""

from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np
import mujoco as mj


ROOT = Path(__file__).resolve().parent


PADS = {"A": (0.162, 0.084), "B": (0.162, -0.084)}
DELTA = 0.020
DIRECTIONS = {
    "forward": (0, 1, 0),
    "back": (0, -1, 0),
    "left": (-1, 0, 0),
    "right": (1, 0, 0),
    "up": (0, 0, 1),
    "down": (0, 0, -1),
}


def microwave(xml, world):
    assets = xml.find("asset")
    for name, color in (
        ("steel", ".59 .65 .71 1"),
        ("silver", ".84 .87 .92 1"),
        ("bezel", ".036 .048 .062 1"),
    ):
        ET.SubElement(
            assets, "material", name=name, rgba=color, specular=".65", shininess=".48"
        )
    ET.SubElement(
        assets,
        "texture",
        type="2d",
        name="grain",
        builtin="flat",
        width="64",
        height="512",
        rgb1="1 1 1",
    )
    assets.find("material[@name='steel']").set("texture", "grain")
    ET.SubElement(
        assets, "material", name="display", rgba=".12 .91 .85 1", emission=".6"
    )
    shell = ET.parse(ROOT / "cabinet.xml").getroot().find("body")

    def trim(pos, size, material="bezel", body=shell):
        ET.SubElement(
            body,
            "geom",
            type="box",
            pos=" ".join(map(str, pos)),
            size=" ".join(map(str, size)),
            material=material,
            contype="0",
            conaffinity="0",
            mass="0",
        )

    for i in range(10):
        trim((0.1862, 0.078 + i * 0.008, 0.12), (0.0003, 0.0017, 0.024))
        trim((-0.089 + i * 0.009, 0.129, 0.1822), (0.002, 0.027, 0.0003))
    for x in (0.137, 0.159, 0.171):
        for dx in (-0.004, 0.004):
            trim((x + dx, -0.0093, 0.14), (0.0008, 0.0004, 0.007), "display")
        for dz in (-0.007, 0.007):
            trim((x, -0.0093, 0.14 + dz), (0.004, 0.0004, 0.0008), "display")
    for dz in (-0.003, 0.003):
        trim((0.148, -0.0093, 0.14 + dz), (0.001, 0.0004, 0.001), "display")
    for i in range(3):
        for j in range(3):
            trim(
                (0.138 + 0.016 * i, -0.008, 0.084 + 0.014 * j),
                (0.005, 0.001, 0.003),
                "steel",
            )
    for i in range(18):
        trim(
            (0.092, -0.0073, 0.037 + i * 0.0058),
            (0.066, 0.0002, 0.0004),
            body=shell.find("body"),
        )
    world.append(shell)


def model(cabinet=False):
    xml = ET.parse(ROOT / "panda.xml").getroot()
    xml.find("compiler").set("meshdir", str(ROOT / "assets"))
    xml.remove(xml.find("keyframe"))
    env = ET.parse(ROOT / "scene.xml").getroot()
    xml.find("option").attrib.update(env.find("option").attrib)
    xml.append(env.find("visual"))
    ET.SubElement(xml.find("visual"), "map", znear=".001")
    xml.find("asset").extend(env.find("asset"))
    world = xml.find("worldbody")
    world.find("body").attrib.update(pos="0 .465 0", quat=".70710678 0 0 -.70710678")
    for body in world.iter("body"):
        body.set("gravcomp", "1")
    ET.SubElement(
        world.find(".//body[@name='hand']"),
        "site",
        name="tcp",
        pos="0 0 .103",
        size=".001",
        rgba="0 0 0 0",
    )
    # Virtual camera between the fingers, looking along the tool axis.
    ET.SubElement(
        world.find(".//body[@name='hand']"),
        "camera",
        name="wrist",
        pos="0 0 .065",
        xyaxes="0 -1 0 -1 0 0",
        fovy="88",
    )
    for obj in env.find("worldbody"):
        name = obj.get("name")
        if cabinet and name in ("orange", "blue", "green_zone", "yellow_zone"):
            continue
        if name == "main":
            obj.attrib.update(
                pos=".84 -1.17 1.04", xyaxes=".846 .534 0 -.230 .364 .902", fovy="36"
            )
        if obj.get("type") == "plane":
            obj.set("size", "0 0 .1")
        if name == "table":
            obj.attrib.update(pos="0 .12 -.024", size=".60 .50 .024")
        if name == "orange":
            obj.set("pos", "-.165 .08 .026")
        if name == "blue":
            obj.set("pos", "-.145 -.09 .026")
        for g in obj.iter("geom"):
            if "type" not in g.attrib:
                g.set("type", "box")
            g.attrib.update(
                friction="1.4 .005 .0001", solref=".006 1", solimp=".95 .99 .001"
            )
        world.append(obj)
    if cabinet:
        world.find("body").attrib.update(pos="-.52 .16 0", quat=".988771 0 0 -.149438")
        world.find(".//camera[@name='wrist']").set("xyaxes", "0 1 0 1 0 0")
        world.find("camera[@name='main']").attrib.update(
            pos=".91 -1.23 .88", xyaxes=".818 .575 0 -.190 .270 .944", fovy="30"
        )
        world.find("camera[@name='top']").attrib.update(
            pos="-.065 .015 1.0", xyaxes="1 0 0 0 1 0", fovy="22"
        )
        ET.SubElement(
            world,
            "camera",
            name="side",
            pos=".98 .025 .124",
            xyaxes="0 1 0 0 0 1",
            fovy="18",
        )
        microwave(xml, world)
        ET.SubElement(xml.find("contact"), "exclude", body1="cabinet", body2="door")
    xml.find(".//general[@name='actuator8']").attrib.update(
        gainprm="0.188235294 0 0", biasprm="0 -1200 -18"
    )
    for g in world.iter("geom"):
        if g.get("class", "").startswith("fingertip"):
            g.attrib.update(
                friction="1.6 .005 .0001", solref=".005 1", solimp=".97 .99 .001"
            )
    m = mj.MjModel.from_xml_string(ET.tostring(xml, encoding="unicode"))
    if cabinet:
        tex = m.texture("grain")
        # Fine parallel machining lines, with the same finish on every reset.
        noise = np.random.default_rng(21).normal(238, 9, (512, 1, 1))
        start = int(tex.adr[0])
        m.tex_data[start : start + 512 * 64 * 3].reshape(512, 64, 3)[:] = np.clip(
            noise, 0, 255
        )
    return m


class Table:
    def __init__(self, cabinet=False):
        self.cabinet = cabinet
        self.model = model(cabinet)
        self.data = mj.MjData(self.model)
        self.ik = mj.MjData(self.model)
        self.dofs = np.array(
            [self.model.joint(f"joint{i}").dofadr[0] for i in range(1, 8)]
        )
        self.qidx = np.array(
            [self.model.joint(f"joint{i}").qposadr[0] for i in range(1, 8)]
        )
        self.aidx = np.array(
            [self.model.actuator(f"actuator{i}").id for i in range(1, 8)]
        )
        self.limits = self.model.actuator_ctrlrange[self.aidx]
        self.jac = np.empty((6, self.model.nv))
        self.reset()

    def reset(self):
        mj.mj_resetData(self.model, self.data)
        self.closed = False
        self.yaw = self.pitch = 0.0
        self.target = np.array(
            [0.0, -0.065, 0.195] if self.cabinet else [0.0, 0.015, 0.165]
        )
        self.q = self.solve(
            self.target,
            np.array(
                [0.0, -0.3, 0.0, -2.25, 0.0, 1.95, -0.4 if self.cabinet else 0.785398]
            ),
        )
        self.data.qpos[self.qidx] = self.data.ctrl[self.aidx] = self.q
        for i in (1, 2):
            self.data.joint(f"finger_joint{i}").qpos[0] = 0.04
        self.data.actuator("actuator8").ctrl[0] = 255
        self.step(100)

    def step(self, n):
        mj.mj_step(self.model, self.data, nstep=n)
        mj.mj_forward(self.model, self.data)

    def pos(self, name):
        return tuple(map(float, self.data.body(name).xpos))

    def placed(self, name):
        # Score only released, settled blocks entirely inside the square.
        body = self.data.body(name)
        x, y, z = self.pos(name)
        if abs(z - 0.025) > 0.002 or max(abs(body.cvel)) > 0.02:
            return None
        if any(
            self.model.geom(name).id in c.geom
            and self.model.geom("table").id not in c.geom
            for c in self.data.contact
        ):
            return None
        rx, ry = [sum(abs(row)) * 0.025 for row in body.xmat.reshape(3, 3)[:2]]
        for pad, (a, b) in PADS.items():
            if abs(x - a) + rx <= 0.06 and abs(y - b) + ry <= 0.06:
                return pad
        return None

    def gap(self):
        return sum(float(self.data.joint(f"finger_joint{i}").qpos[0]) for i in (1, 2))

    def contact(self):
        # Only fingertip contact signals. Object identities are not exposed.
        fingers = {self.model.body(name).id for name in ("left_finger", "right_finger")}
        touching = set()
        for c in self.data.contact:
            if c.dist > 0:
                continue
            pair = {int(self.model.geom_bodyid[g]) for g in c.geom}
            if len(pair & fingers) == 1:
                touching |= pair & fingers
        return len(touching)

    def wrist_angles(self):
        rot = self.data.site("tcp").xmat.reshape(3, 3)
        return np.rad2deg(
            [np.arctan2(rot[2, 0], -rot[2, 2]), np.arctan2(rot[1, 1], rot[0, 1])]
        )

    def solve(self, point, q, yaw=None, pitch=None):
        d = self.ik
        q = q.copy()
        angle = np.deg2rad(self.yaw if yaw is None else yaw)
        c, s = np.cos(angle), np.sin(angle)
        desired = np.array([[s, -c, 0], [-c, -s, 0], [0, 0, -1.0]])
        if self.cabinet:
            a = np.deg2rad(self.pitch if pitch is None else pitch)
            ca, sa = np.cos(a), np.sin(a)
            desired = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]) @ np.array(
                [[0.0, 1.0, 0.0], [ca, 0.0, sa], [sa, 0.0, -ca]]
            )
        for _ in range(48):
            d.qpos[self.qidx] = q
            mj.mj_fwdPosition(self.model, d)
            tcp = d.site("tcp")
            diff = np.r_[
                point - tcp.xpos,
                0.5 * np.cross(tcp.xmat.reshape(3, 3).T, desired.T).sum(axis=0),
            ]
            if np.linalg.norm(diff) < 0.00005:
                return q
            mj.mj_jacSite(self.model, d, self.jac[:3], self.jac[3:], tcp.id)
            j = self.jac[:, self.dofs]
            dq = j.T @ np.linalg.solve(j @ j.T + np.eye(6) * 0.0001, diff)
            if self.cabinet:
                # Reassign motion to the remaining joints at an active position limit.
                for _ in range(6):
                    clipped = np.clip(q + dq, *self.limits.T) - q
                    hits = np.abs(dq - clipped) > 1e-8
                    if not hits.any():
                        break
                    j[:, hits] = 0
                    dq = clipped + j.T @ np.linalg.solve(
                        j @ j.T + np.eye(6) * 0.0001,
                        diff - self.jac[:, self.dofs] @ clipped,
                    )
            q = np.clip(q + np.clip(dq, -0.12, 0.12), *self.limits.T)
        raise ValueError("目标超出范围")

    def motion(self, action, steps=1):
        """One relative displacement or one finger command. No compound actions."""
        if type(steps) is not int or not 1 <= steps <= 8:
            raise ValueError("步数应在 1–8 之间")
        if action in ("close", "open"):
            if steps != 1:
                raise ValueError("夹爪只接受单次开合")
            self.closed = action == "close"
            self.data.actuator("actuator8").ctrl[0] = 0 if self.closed else 255
            for _ in range(6):
                self.step(20)
                yield
            return
        if self.cabinet and action in ("cw", "ccw", "tilt", "untilt"):
            angle = (
                (1 if action == "ccw" else -1) * 15 * steps
                if action in ("cw", "ccw")
                else 0
            )
            tilt = (
                (1 if action == "tilt" else -1) * 15 * steps
                if action in ("tilt", "untilt")
                else 0
            )
            if not 0 <= self.pitch + tilt <= 90:
                raise ValueError("俯仰角范围为 0–90°")
            if abs(self.yaw + angle) > 120:
                raise ValueError("偏航角范围为 ±120°")
            q = self.q
            path = []
            for u in np.linspace(0.0, 1.0, 5 * steps + 1)[1:]:
                q = self.solve(
                    self.target,
                    q,
                    self.yaw + angle * (u * u * (3 - 2 * u)),
                    self.pitch + tilt * (u * u * (3 - 2 * u)),
                )
                path.append(q)
            yield from self.follow(path, rotation=True)
            self.yaw += angle
            self.pitch += tilt
            return
        if action not in DIRECTIONS:
            raise ValueError("未知动作")
        goal = np.round(self.target + steps * DELTA * np.array(DIRECTIONS[action]), 6)
        if not (
            -0.24 <= goal[0] <= 0.24
            and -0.165 <= goal[1] <= 0.165
            and 0.015 <= goal[2] <= 0.285
        ):
            raise ValueError("已到工作区边界")
        # Preflight IK before moving. All translations use the same profile.
        q = self.q
        path = []
        # A longer straight stroke settles only once. Bound Cartesian velocity
        # and ease in/out to avoid jerk when a block is held by friction.
        count = 4 if steps == 1 else steps * 2 + 3
        for i in range(1, count + 1):
            u = i / count
            if steps > 1:
                u = u * u * (3 - 2 * u)
            q = self.solve(self.target + (goal - self.target) * u, q)
            path.append(q)
        yield from self.follow(path)
        self.target = goal

    def follow(self, path, rotation=False):
        # Abort a blocked stroke without storing an unreachable command as the
        # origin of the next relative jog. No knowledge of the scene is used.
        def blocked(limit):
            if not self.cabinet:
                return False
            self.ik.qpos[self.qidx] = self.data.ctrl[self.aidx]
            mj.mj_fwdPosition(self.model, self.ik)
            ref, actual = self.ik.site("tcp"), self.data.site("tcp")
            return np.linalg.norm(ref.xpos - actual.xpos) > limit or (
                rotation
                and np.dot(ref.xmat, actual.xmat) < 1 + 2 * np.cos(np.deg2rad(19))
            )

        def stop():
            # Retract along the preflighted path to the last commanded pose.
            for previous in reversed(travelled):
                self.data.ctrl[self.aidx] = previous
                self.step(20)
                yield
            self.step(160)
            raise ValueError("运动受阻，已撤回指令")

        travelled = [self.q]
        for q in path:
            self.data.ctrl[self.aidx] = q
            self.step(20)
            yield
            if blocked(0.033):
                yield from stop()
            travelled.append(q)
        for _ in range(3):
            self.step(55)
            yield
        if blocked(0.014):
            yield from stop()
        self.q = path[-1]
