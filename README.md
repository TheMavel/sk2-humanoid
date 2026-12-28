<h1 align="center">SK-2</h1>
<p align="center"><b>3D-printable humanoid robot skeletons, moved by motors and ropes</b><br>SK-2 is 1.70 m tall, SK-2 Mini is 90 cm. All files are free.</p>

<p align="center"><img src="media/hero.gif" width="900" alt="SK-2 and SK-2 Mini dancing next to each other in the simulation"></p>

<p align="center">
<a href="https://themavel.github.io/sk2-humanoid/"><b>3D model in your browser</b></a> &nbsp;·&nbsp;
<a href="https://themavel.github.io/sk2-humanoid/build.html"><b>Build guide and shopping list</b></a> &nbsp;·&nbsp;
<a href="https://github.com/TheMavel/sk2-humanoid/releases/latest"><b>Download</b></a> &nbsp;·&nbsp;
<a href="README.de.md">Deutsch</a>
</p>

> [!IMPORTANT]
> **Not printed yet. That is the challenge.** I designed and simulated both robots, but I have not built either of them. Every picture here is a render, and every number is calculated. Expect parts that need changes. If you print something, [please show me](https://github.com/TheMavel/sk2-humanoid/issues/new?template=build_report.yml).

## The two robots

| <img src="media/sk2-mini/01_cover.jpg" width="420" alt="SK-2 Mini, render"> | <img src="media/sk2/01_cover.jpg" width="420" alt="SK-2, render"> |
|---|---|
| **[SK-2 Mini](sk2-mini/)** | **[SK-2](sk2/)** |
| 90 cm, 8.1 kg | 1.70 m, 22.6 kg |
| 28 motors | 41 motors |
| 147 printed parts, about 100 h | 167 printed parts, about 310 h |
| about 2,500 € in parts | about 6,050 € in parts |
| walks at 0.49 m/s, 1.1 h per charge | walks at 0.75 m/s, 1.8 h per charge |

Weight, speed and battery life are calculated. Print times are slicer estimates for a Bambu Lab P2S. Everything fits a 256 mm bed.

## What they can do in the simulation

**SK-2 Mini**

| Walking | Climbing steps | Lifting a box | Kicking a ball |
|:-:|:-:|:-:|:-:|
| ![Walking](media/sk2-mini/motion_walking.gif) | ![Climbing steps](media/sk2-mini/motion_steps.gif) | ![Lifting a box](media/sk2-mini/motion_lifting.gif) | ![Kicking a ball](media/sk2-mini/motion_kicking.gif) |

**SK-2**

| Walking | Climbing steps | Lifting a box | Boxing |
|:-:|:-:|:-:|:-:|
| ![Walking](media/sk2/motion_walking.gif) | ![Climbing steps](media/sk2/motion_steps.gif) | ![Lifting a box](media/sk2/motion_lifting.gif) | ![Boxing](media/sk2/motion_boxing.gif) |

They also sit down, squat, wave, jump, balance on one leg and turn around. [Play all motions in the 3D viewer](https://themavel.github.io/sk2-humanoid/). The motions are scripted. The robot keeps its balance by itself, but it does not see stairs or boxes. [Numbers and limits](docs/simulation.md)

## Part by part

You do not have to build a whole robot. Every body part has its own print project and shopping list.

### Head

| <img src="docs/img/sk2-mini_head.jpg" width="400" alt="Head of SK-2 Mini, render"> | <img src="docs/img/sk2_head.jpg" width="400" alt="Head of SK-2, render"> |
|---|---|
| **Mini:** two servos turn and tilt the head | **SK-2:** three servos in the chest hold the head on three ropes |
| 12 parts, 2 motors, 101 €<br>[Print project](sk2-mini/bambu/SK2-Mini_head.3mf) · [Shopping list](sk2-mini/shopping/1_head.csv) | 11 parts, 3 motors, 146 €<br>[Print project](sk2/bambu/SK2_head.3mf) · [Shopping list](sk2/shopping/1_head.csv) |

The eyes hold two camera modules. The Mini skull also exists as a [desk model](sk2-mini/skull/): about 9 hours, 180 g, no screws. That is the easiest way to start.

### Hands

| <img src="docs/img/sk2-mini_hand.jpg" width="400" alt="Hand of SK-2 Mini, render"> | <img src="docs/img/sk2_hand.jpg" width="400" alt="Hand of SK-2, render"> |
|---|---|
| **Mini:** three fingers and a thumb. One servo closes the whole hand | **SK-2:** four fingers and a thumb. Seven servos in the forearm pull the ropes |
| 36 parts, 2 motors, 63 € for both hands<br>[Print project](sk2-mini/bambu/SK2-Mini_hands.3mf) · [Shopping list](sk2-mini/shopping/4_hands.csv) | 60 parts, 14 motors, 515 € for both hands<br>[Print project](sk2/bambu/SK2_hands.3mf) · [Shopping list](sk2/shopping/4_hands.csv) |

### Arms

| <img src="docs/img/sk2-mini_arm.jpg" width="400" alt="Arm of SK-2 Mini, render"> | <img src="docs/img/sk2_arm.jpg" width="400" alt="Arm of SK-2, render"> |
|---|---|
| **Mini:** the servos sit directly in the joints | **SK-2:** the shoulder motors sit in the chest, and a rope runs through the hollow shoulder axle |
| 28 parts, 10 motors, 354 € for both arms<br>[Print project](sk2-mini/bambu/SK2-Mini_arms.3mf) · [Shopping list](sk2-mini/shopping/3_arms.csv) | 34 parts, 10 motors, 1,689 € for both arms<br>[Print project](sk2/bambu/SK2_arms.3mf) · [Shopping list](sk2/shopping/3_arms.csv) |

### Torso

| <img src="docs/img/sk2-mini_torso.jpg" width="400" alt="Torso of SK-2 Mini, render"> | <img src="docs/img/sk2_torso.jpg" width="400" alt="Torso of SK-2, render"> |
|---|---|
| **Mini:** the ribs protect battery and computer | **SK-2:** four vertebrae carry circuit boards, like a nerve cord |
| 17 parts, 2 motors, 226 €<br>[Print project](sk2-mini/bambu/SK2-Mini_torso.3mf) · [Shopping list](sk2-mini/shopping/2_torso.csv) | 12 parts, 2 motors, 526 €<br>[Print project](sk2/bambu/SK2_torso.3mf) · [Shopping list](sk2/shopping/2_torso.csv) |

### Legs

| <img src="docs/img/sk2-mini_leg.jpg" width="400" alt="Leg of SK-2 Mini, render"> | <img src="docs/img/sk2_leg.jpg" width="400" alt="Leg of SK-2, render"> |
|---|---|
| **Mini:** the shin fits the bed in one piece | **SK-2:** thigh and shin are cut in two and pinned together |
| 54 parts, 12 motors, 1,220 € for both legs<br>[Print project](sk2-mini/bambu/SK2-Mini_legs.3mf) · [Shopping list](sk2-mini/shopping/5_legs.csv) | 50 parts, 12 motors, 2,572 € for both legs<br>[Print project](sk2/bambu/SK2_legs.3mf) · [Shopping list](sk2/shopping/5_legs.csv) |

In both robots, four motors sit in each thigh and two in the pelvis. Two crossed ropes move the whole foot. That keeps the shin light.

## Shopping list by body part

| | SK-2 Mini | SK-2 |
|---|--:|--:|
| Head and neck | [101 €](sk2-mini/shopping/1_head.csv) | [146 €](sk2/shopping/1_head.csv) |
| Torso and pelvis | [226 €](sk2-mini/shopping/2_torso.csv) | [526 €](sk2/shopping/2_torso.csv) |
| Both arms | [354 €](sk2-mini/shopping/3_arms.csv) | [1,689 €](sk2/shopping/3_arms.csv) |
| Both hands | [63 €](sk2-mini/shopping/4_hands.csv) | [515 €](sk2/shopping/4_hands.csv) |
| Both legs | [1,220 €](sk2-mini/shopping/5_legs.csv) | [2,572 €](sk2/shopping/5_legs.csv) |
| Battery, computer, power distribution | [510 €](sk2-mini/shopping/6_power_and_computer.csv) | [602 €](sk2/shopping/6_power_and_computer.csv) |
| **Whole robot** | **[2,474 €](sk2-mini/BOM.csv)** | **[6,050 €](sk2/BOM.csv)** |

Arms, hands and legs are priced as pairs. One side costs about half. Only motor prices come from price lists, the rest is estimated. Spare parts, shipping and tools come on top. For the whole Mini I expect 3,000 to 3,300 €.

## How it works

- **Closed rope loops.** One motor pulls a joint in both directions. An earlier version needed 111 motors, this one needs 41.
- **Heavy parts close to the body.** Light arms and legs need less power to swing.
- **Grown bones.** A calculation removes material where no force flows. What remains looks like bone.
- **All cables are planned**, including the loops across moving joints.

![All printed parts of SK-2 Mini](media/sk2-mini/04_all_printed_parts.jpg)

More in [docs/design.md](docs/design.md).

## The challenge

| Level | What you do |
|---|---|
| 1 | Print one part, for example the skull or a finger |
| 2 | Build a hand, arm or leg without motors and move it by pulling the ropes |
| 3 | Put the motors in |
| 4 | Make the whole robot stand |
| 5 | Make it walk |

**[Show what you printed](https://github.com/TheMavel/sk2-humanoid/issues/new?template=build_report.yml)**, even if it failed. Failed prints help the most.

This is still open, and here you can help:

- Many pulleys and motor mounts have no screw holes yet
- Rope tensioners and rope ends are not designed
- No circuit diagrams and no firmware
- Real friction, play and layer strength are unknown
- SK-2: the strength of the split and pinned bones is not calculated

## Files

| Folder | Content |
|---|---|
| [`sk2-mini/`](sk2-mini/), [`sk2/`](sk2/) | `bambu/` print projects, for each body part and for the whole robot. `stl/` single files in print position. `shopping/` lists by body part. `urdf/` robot description for MuJoCo, Isaac Sim, PyBullet or ROS |
| [`docs/`](docs/) | [Building](docs/building.md), [design](docs/design.md), [simulation](docs/simulation.md), 3D viewer and build guide |
| [`source/`](source/) | Python source of the CAD and the simulation, comments in German |

Print settings: PETG, 0.2 mm layers, 4 walls, 100 % infill, tree supports. The skull desk model has its own settings.

## Safety

Both batteries have 43 V, and the leg motors can crush or break fingers. Use a fuse and an emergency stop. Keep your hands away from the ropes, and hang the robot on a safety rope before the first power-up. If you press the emergency stop, it collapses. You build and run it at your own risk.

## Licence

[CC BY-NC-SA 4.0](LICENSE.md). Build it, change it and share it. Name TheMavel with a link to this page, share your version under the same licence and do not sell it. For commercial use, ask me first.
