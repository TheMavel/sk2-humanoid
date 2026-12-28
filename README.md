# SK-2: 3D-printable, rope-driven humanoid robot skeleton

![SK-2 at 1.70 m next to SK-2 Mini at 90 cm, both rendered](media/sk2/03_size_comparison.jpg)

> [!WARNING]
> **Not printed yet.** I have not printed or built either robot. Every picture and video here is a render, and every number is calculated or simulated. Treat this as design data to build on, not as a finished kit. Expect parts that need changes.

Two humanoid robot skeletons with printed bones, steel ropes as tendons and motors close to the body. Everything you need to start is here: STL files, Bambu Studio projects, a robot description for your own simulation, parts lists and the source code of the CAD and the simulation.

**[Open the interactive 3D model](https://themavel.github.io/sk2-humanoid/)**: turn it, take it apart, cut it open and play all simulated motions in your browser.

**Deutsch:** [README.de.md](README.de.md)

| | [SK-2 Mini](sk2-mini/) | [SK-2](sk2/) |
|---|---|---|
| | ![SK-2 Mini](media/sk2-mini/01_cover.jpg) | ![SK-2](media/sk2/01_cover.jpg) |
| Height | 90 cm | 1.70 m |
| Weight (calculated) | 8.1 kg | 22.6 kg |
| Motors | 28: 14 RobStride EduLite 05, 14 Feetech ST3215 | 41: 7 RobStride 02, 15 RobStride 00, 19 Feetech ST3215 |
| Printed parts | 147 | 167 |
| Printing (slicer estimate) | 10 plates, about 100 h, 2.3 kg PETG | 23 plates, about 310 h, 9.5 kg PETG |
| Parts list | about 2,500 € | about 6,050 € |
| Walking speed (simulated) | 0.49 m/s | 0.75 m/s |
| Walking time per charge (calculated) | 1.1 h | 1.8 h |

All parts fit a 256 × 256 mm bed. The parts lists do not include spare parts, shipping for every small order or tools. For the Mini I expect 3,000 to 3,300 € in total.

![SK-2 Mini walking in the simulation](media/sk2-mini/SK2-Mini_walking.gif)

## The challenge

Take the data, print it, break it, fix it, make it better.

| Level | What you do |
|---|---|
| 1 | Print one part. The [Mini skull](sk2-mini/skull/) is a good start: about 9 hours, 180 g, no screws |
| 2 | Build one leg or arm without motors and move it by pulling the ropes |
| 3 | Put motors into one leg or arm |
| 4 | Make the whole robot stand |
| 5 | Make it walk |

**Did you print something? [Show it here](../../issues/new?template=build_report.yml).** I would really like to see it, even if it failed. Failed prints help the most.

## What is special about it

- **Closed rope loops.** One motor pulls a joint in both directions. That halves the number of motors compared to one motor per muscle.
- **Heavy parts sit near the hips.** The knee and calf motors are in the thigh. Two crossed ropes move the whole foot, so the shin stays light.
- **Grown bones.** Topology optimisation keeps material only where force flows.
- **A spine that carries the electronics.** In SK-2 four circuit boards sit in the vertebrae, like a nerve cord.
- **Every cable is routed in the model**, including the loops across moving joints.

More in [docs/design.md](docs/design.md).

## What works in the simulation

Both robots walk, climb steps, sit down, lift a box, squat, wave, kick a ball, jump, balance on one leg, box, dance and turn around. They also catch pushes while walking, up to a limit. The numbers and the weak spots are in [docs/simulation.md](docs/simulation.md).

They play fixed motions and only keep their balance by themselves. They do not see stairs, chairs or boxes.

## What is in here

| Folder | Content |
|---|---|
| [`sk2-mini/`](sk2-mini/), [`sk2/`](sk2/) | `stl/` by colour and already in print position, `bambu/` project with all plates, `urdf/` robot description, `BOM.csv`, `print_list.csv` |
| [`sk2-mini/skull/`](sk2-mini/skull/) | The Mini skull as a desk model |
| [`docs/`](docs/) | [Building](docs/building.md), [design](docs/design.md), [simulation](docs/simulation.md) and the 3D viewer |
| [`source/`](source/) | Python source of the CAD and the simulation (comments in German) |
| [`media/`](media/) | Renders and short animations |

ZIP files for download and the trailers are under [Releases](../../releases).

## Start here

- **Print a part:** open `bambu/*_all_plates.3mf` in Bambu Studio, or take single files from `stl/`. PETG, 0.2 mm layers, 4 walls, 100 % infill, tree supports. Read [docs/building.md](docs/building.md) first.
- **Simulate it:** load `urdf/sk2_mini.urdf` or `urdf/sk2.urdf` in MuJoCo, Isaac Sim, PyBullet or ROS. 22 joints, with masses, inertias and motor limits. Read [docs/simulation.md](docs/simulation.md) for the ankle.
- **Change the design:** see [source/README.md](source/README.md).

## Where help is needed most

1. **Fasteners.** Many pulleys and motor mounts have no screw holes yet. They need measurements from real motors.
2. **Rope tensioners and rope ends** are not designed.
3. **Electronics.** There are no circuit diagrams and no firmware.
4. **Print tests.** Real friction, play and layer strength are unknown.
5. **Split bones of SK-2.** Rib cage, thighs and shins are cut in two and pinned. The strength of these joints is not calculated.
6. **Control.** Getting up from the floor, running and walking downstairs are not simulated.

Open an issue or a pull request. [CONTRIBUTING.md](CONTRIBUTING.md) is short.

## Safety

Both batteries have 43 V, and the leg motors can crush or break fingers. Use a fuse and an emergency stop. Keep hands away from the ropes, hang the robot on a safety rope before the first power-up and never charge it unattended. If you press the emergency stop, the robot collapses. You build and run it at your own risk.

## Licence

[CC BY-NC-SA 4.0](LICENSE.md). Build it, change it and share it. Name TheMavel and link to this page, share your version under the same licence and do not sell it. If you want to use it commercially, ask me first.
