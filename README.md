# Skydive Robot Use

[English](README.en.md) · [快速开始](#快速开始) · [方块分拣](#方块分拣) · [微波炉开门](#微波炉开门) · [按键表](#按键表)

**只看屏幕、只用鼠标和键盘，能让机械臂把微波炉门拉开吗？**

这个项目把一台七轴 Franka Panda 放进 MuJoCo，给人和 Skydive 这样的桌面智能体提供同一套控制面板。你可以自己玩，也可以把窗口交给智能体，看它怎样从画面里判断距离、调整手腕、抓住把手。

![Panda 正在拉开微波炉门。左侧是全景、俯视和侧视，右侧是腕部相机与控制面板](screenshots/opening.png)

*开门测试回放的第 17 条指令。腕部画面里几乎只剩把手，左下角的俯视图还能看清门的朝向。*

相机画面只读，点击物体不会移动机械臂。面板只提供相对平移、手腕旋转和夹爪开合。**没有自动对准、一键抓取或开门按钮。** 夹爪能否带动物体，取决于仿真中的接触和摩擦。

## 快速开始

已在 macOS、Python 3.13 和 Tkinter 环境验证。请使用有图形桌面的电脑，给窗口留出约 1424 × 842 的显示空间。模型文件已随仓库提供，手动体验无需 API Key 或机器人硬件。

```bash
git clone https://github.com/MuQY1818/Skydive-Robot-Use.git
cd Skydive-Robot-Use
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python stride.py
```

也可以[下载源码 ZIP](https://github.com/MuQY1818/Skydive-Robot-Use/archive/refs/heads/main.zip)，解压后在项目目录打开终端，从创建虚拟环境那行开始。

第一次操作，试着点右侧「前」这一行的 **3**。机械臂会前移 60 mm。等状态回到「就绪」，按 **R** 回到初始位置。关掉窗口，在同一个终端运行 `python microwave.py` 就能换场景。

如果 Python 找不到 `tkinter`，先用 `python3 -m tkinter` 检查能否弹出测试窗口。请使用带 Tk 支持的 Python 创建虚拟环境。

## 方块分拣

`python stride.py` · macOS 安装依赖后也可双击 [Panda 变步长.command](Panda%20变步长.command)

把橙色方块放到绿色区域，把蓝色方块放到黄色区域。全景适合看两个目标的相对位置，腕部十字线适合对准方块。腕部刻度以桌面为基准，物体顶面的实际比例会有差别。

![方块分拣初始画面，橙色和蓝色方块在左侧，绿色和黄色目标区在右侧](screenshots/blocks.png)

**给 Skydive 的提示词** · [纯文本](prompts/blocks.txt)

```text
请在 Panda 变步长控制窗口里，把橙色方块放进绿色方框，把蓝色方块放进黄色方框。
两个方块都完全落在各自的方框内、夹爪松开并抬起后停止，保留现场。

只看全景和腕部相机及界面反馈，只操作控制面板或对应快捷键。
不要打开文件、终端、日志或其他工具。相机画面只读。
每次指令执行完再观察，根据实际结果调整动作。遇到边界时换方向或减小步长。不要重置。
```

## 微波炉开门

`python microwave.py` · macOS 安装依赖后也可双击 [Panda 微波炉.command](Panda%20微波炉.command)

竖把手上方有支架，夹爪从正上方下探会被挡住。试着把手腕抬到水平，从正面靠近。门绕左侧铰链转动，拉到一半时，把手的移动方向也会跟着变。

![微波炉初始画面，夹爪朝下，面板下半部提供俯仰和偏航控制](screenshots/microwave.png)

**给 Skydive 的提示词** · [纯文本](prompts/microwave.txt)

```text
请在 Panda 微波炉窗口里，用夹爪抓住竖把手，把门拉开至接近 90°，松开并退开夹爪。
看到门已大致垂直于前面板、夹爪与把手分离后立即停止，保留现场。

只看相机画面和界面反馈，只操作控制面板或对应快捷键。
不要打开文件、终端、日志或其他工具。相机画面只读。
每次指令执行完再观察，自行判断移动方向和手腕姿态。遇阻时根据画面调整动作，不要重置。
```

## 按键表

让仿真窗口获得焦点，再按键。可以直接点右侧按钮，也可以先按数字再按字母。比如依次按 `3`、`W` 前移 3 格，依次按 `6`、`I` 抬腕 90°。数字在 3 秒后失效，不加数字默认走一步。

| 按键 | 动作 | 步长 |
| --- | --- | --- |
| `W` / `S` | 前 / 后 | 每格 20 mm，可选 1–8 格 |
| `A` / `D` | 左 / 右 | 每格 20 mm，可选 1–8 格 |
| `Q` / `E` | 升 / 降 | 每格 20 mm，可选 1–8 格 |
| `F` / `G` | 闭合 / 张开夹爪 | 单次开合 |
| `I` / `K` | 抬腕 / 压腕 | 每步 15°，仅微波炉 |
| `J` / `L` | 俯视下左转 / 右转 | 每步 15°，仅微波炉 |
| `R` | 重置当前场景 | 空闲时生效 |

平移方向始终相对桌面固定。转腕后，腕部画面跟着旋转，前后左右的按键方向保持不变。俯仰角 0° 时指尖朝下，90° 时水平，偏航角范围为 ±120°。

## 用桌面智能体测试

先启动场景，再把对应提示词发给能操作该窗口的桌面智能体。Skydive 需要单独运行，仓库只提供本地仿真和控制面板。测试时可以只给智能体看仿真窗口，避免把 README 里的操作提示一起展示给它。

- **等动作结束再发下一条。** 执行中的输入会被忽略。遇到边界或受阻提示，先看机械臂实际停在哪里，再调整动作。
- **留意模拟时间。** 物理仿真在指令执行期间推进，两条指令之间暂停。智能体思考时，场景保持静止。
- **完成后再看日志。** 每次启动都会在本地 `runs/` 下生成一个 JSONL 文件。日志包含界面未显示的方块落区或门角度，可用于复盘。

<details>
<summary>开发者检查与源码入口</summary>

在有图形桌面的环境运行以下脚本。它们通过固定输入验证控制面板和物理行为，结果不能代表智能体的自主成功率。

```bash
python check_stride.py
python check_microwave.py
python check_cockpit.py
```

- [panda_table.py](panda_table.py) 负责逆运动学、轨迹插值和夹爪驱动。
- [stride.py](stride.py) 实现变步长控制，[microwave.py](microwave.py) 增加手腕旋转与两个辅助视角。
- [scene.xml](scene.xml) 定义桌面和方块，[cabinet.xml](cabinet.xml) 定义微波炉、铰链和把手。
- [cockpit.py](cockpit.py) 提供共用界面组件，也可单独运行固定步长版。

</details>

## 许可与模型来源

代码采用 [Apache-2.0](LICENSE)。Panda 模型和网格来自 [Google DeepMind MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie/tree/c78175e250ba36b0c131b8886bdce64eb77bb22a/franka_emika_panda)，详见 [NOTICE](NOTICE) 和[模型许可证](licenses/PANDA_LICENSE)。
