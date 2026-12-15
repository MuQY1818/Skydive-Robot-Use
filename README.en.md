# Skydive Robot Use

[简体中文](README.md) · [Quick start](#quick-start) · [Sort the blocks](#sort-the-blocks) · [Open the microwave](#open-the-microwave) · [Controls](#controls)

**Can a desktop agent open a microwave door using only the screen, mouse and keyboard?**

Try it with a seven-axis Franka Panda in MuJoCo. You and a computer-use agent such as Skydive get the same camera views and control panel. Drive the arm yourself or give the agent one of the prompts below.

![Panda pulling the door open, with overhead and side views below the main camera and the wrist view above the controls](screenshots/opening.png)

*Command 17 of a scripted test. The handle fills the wrist camera, but the overhead view still shows the angle of the door.*

The cameras are read-only. Clicking an object has no effect. You can move the arm along one axis, rotate the wrist or open and close the fingers. There is no automatic alignment, grasp or door-opening command. Contact and friction determine whether the object moves.

## Quick start

Tested on macOS with Python 3.13 and Tkinter. Use a graphical desktop with room for a 1424 × 842 window and a font that supports Chinese. The robot meshes are included. Manual control requires no API key or robot hardware.

```bash
git clone https://github.com/MuQY1818/Skydive-Robot-Use.git
cd Skydive-Robot-Use
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python stride.py
```

Alternatively, [download the source ZIP](https://github.com/MuQY1818/Skydive-Robot-Use/archive/refs/heads/main.zip), extract it and open a terminal in the extracted folder. Start with the virtual environment command above.

Click **3** on the **前** row. The arm moves forward 60 mm. Wait for **就绪** (ready), then press **R** to reset. To switch tasks, close the window and run `python microwave.py` in the same terminal.

If Tkinter is missing, check whether `python3 -m tkinter` opens a test window. Use a Python installation with Tk support to create the virtual environment.

## Sort the blocks

Run `python stride.py`. On macOS, after setup you can also double-click [Panda 变步长.command](Panda%20变步长.command).

Use the wide view to locate both pads and the wrist crosshair to center the fingers over a block. The wrist ruler is calibrated at table height, so its scale changes on raised surfaces.

![Two blocks on the left, green and yellow pads on the right and a wrist camera above the movement buttons](screenshots/blocks.png)

**Agent prompt** · [Chinese original](prompts/blocks.txt)

```text
Control the Panda arm in the 变步长控制 window. Put the orange block fully
inside the green square and the blue block fully inside the yellow square.
Release the blocks, raise the gripper and stop. Leave the final scene visible.

Use only the camera views, panel feedback, buttons and keyboard shortcuts.
Do not open files, terminals, logs or other tools. Wait for each move to
finish, then check the result. If a move hits a limit, try a shorter move
or a different direction. Do not reset.
```

## Open the microwave

Run `python microwave.py`. On macOS, after setup you can also double-click [Panda 微波炉.command](Panda%20微波炉.command).

The upper bracket blocks a top-down approach to the vertical handle. Try tilting the gripper to horizontal and approaching from the front. Watch the overhead view as the handle traces an arc around the left hinge.

![Closed microwave, downward-facing gripper and four camera views with pitch and yaw controls](screenshots/microwave.png)

**Agent prompt** · [Chinese original](prompts/microwave.txt)

```text
Control the Panda arm in the 微波炉 window. Grip the vertical handle, pull
the door open to roughly 90 degrees, release it and move the fingers clear.
Stop as soon as the door is roughly perpendicular to the front panel and
the gripper is clear. Leave the final scene visible.

Use only the camera views, panel feedback, buttons and keyboard shortcuts.
Do not open files, terminals, logs or other tools. Wait for each move to
finish. Choose the direction and wrist orientation from what you see.
If a move is blocked, adjust your approach. Do not reset.
```

## Controls

Focus the window. Click a value in the desired row or press a number followed by a letter. For example, `3` then `W` moves forward 60 mm. In the microwave scene, `6` then `I` tilts the wrist up 90°. The number expires after three seconds. A letter alone moves one step.

| Keys | Panel | Action |
| --- | --- | --- |
| `W` / `S` | 前 / 后 | Forward / back |
| `A` / `D` | 左 / 右 | Left / right |
| `Q` / `E` | 升 / 降 | Up / down |
| `F` / `G` | 闭合 / 张开 | Close / open fingers |
| `I` / `K` | 抬腕 / 压腕 | Tilt up / down, microwave only |
| `J` / `L` | 左转 / 右转 | Turn left / right as seen from above, microwave only |
| `R` | 重置 | Reset while idle |

Translations use 1–8 steps of 20 mm along fixed table axes, even when the wrist camera turns. Each rotation step is 15°. Pitch runs from 0° (down) to 90° (horizontal). Yaw is limited to ±120°.

## Testing a desktop agent

Launch a scene first, then send its prompt to an agent that can operate the window. Skydive runs separately. For an unassisted attempt, keep this page and the test scripts out of view.

- **Wait for completion.** The panel ignores input during motion. Check where the arm stopped after a rejected or blocked move.
- **Simulation time pauses between commands.** The scene stays still while the agent decides what to do next.
- **Inspect logs after the attempt.** Each launch writes a local JSONL file in `runs/`. It contains evaluation data such as block placement or door angle that the panel does not display.

<details>
<summary>Regression tests and source files</summary>

Run these checks on a graphical desktop. They replay fixed inputs to test the GUI and physics. They do not measure an agent’s success rate.

```bash
python check_stride.py
python check_microwave.py
python check_cockpit.py
```

- [panda_table.py](panda_table.py) implements inverse kinematics, trajectory interpolation and gripper control.
- [stride.py](stride.py) implements variable step sizes. [microwave.py](microwave.py) adds wrist rotation and two extra views.
- [scene.xml](scene.xml) defines the table and blocks. [cabinet.xml](cabinet.xml) defines the microwave, hinge and handle.
- [cockpit.py](cockpit.py) contains shared GUI components and a standalone fixed-step controller.

</details>

## License and model credits

[Apache-2.0](LICENSE). The Panda model and meshes come from [Google DeepMind MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/c78175e250ba36b0c131b8886bdce64eb77bb22a/franka_emika_panda). See [NOTICE](NOTICE) and the [model license](licenses/PANDA_LICENSE).
