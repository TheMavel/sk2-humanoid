# Building

**Nobody has built these robots yet.** This page collects what the design and the slicer say. Correct it when you know better.

## Print settings

| Setting | Value |
|---|---|
| Material | PETG. TPU 95A for the two soles |
| Layer | 0.2 mm |
| Walls and infill | 4 walls, 100 % infill. The strength was calculated for solid parts |
| Supports | Tree supports. Grown bones have no flat side |
| Bed | 256 × 256 mm. The 26 cm shin of the Mini only fits diagonally |

The STL files are already in print position. Folders: `1_white_PETG`, `2_blue_PETG`, `3_black_PETG` and one for the TPU soles. The colours are only for looks. `_L` and `_R` mean left and right. `print_list.csv` names the plate, size and weight of every part.

The files in `bambu/` hold the PETG plates for a Bambu Lab P2S, without G-code: one project for the whole robot and one per body part. The soles are not in them. Other printers: import the STL files.

The slicer reports small overhangs without support on the skull and shins of the Mini, and on the skull, both palms and one black neck part of SK-2. Look at them in the preview first.

## Build order for the Mini

1. One finger, then one hand. This tests fit and layer strength
2. Thigh, shin and foot with shafts and bearings, no motors
3. Ropes of one leg. Pull them by hand and check that nothing rubs
4. Motors into the thigh, one joint at a time, with a current limit
5. Pelvis, waist, chest with electronics and battery
6. Arms and head
7. Hang the robot on a safety rope before the first power-up

## Build order for SK-2

1. One finger, then one hand
2. Pin joint test: glue one split shin and load it until it breaks. Please share the result
3. One leg on a test stand, powered from a lab supply with a current limit
4. Pelvis, second leg, computer
5. Chest with battery, first arm with its spring
6. Second arm and head
7. Hang the robot on a safety rope before the first power-up

Rib cage, thighs and shins of SK-2 are longer than the bed. They are cut into two halves, joined with 4 mm steel pins and glue. The column `Pin holes` in the print list shows them. The strength of these joints is **not calculated**. If your printer is big enough, join the halves in the slicer and print them in one piece.

## Shopping

See the folder `shopping/` of each robot for lists by body part, and `BOM.csv` for the whole robot. The [build guide](https://themavel.github.io/sk2-humanoid/build.html) shows both with check boxes. Only the motor prices come from price lists. Everything else is estimated.

Buy one motor of each type first and measure it. Screw patterns and connector positions of the RobStride motors come from data sheets, and the connector of the RobStride 02 was copied from the RobStride 00.

## Not designed yet

- Screw holes in many pulleys and mounts, and all screw lengths
- Rope tensioners and rope ends
- Circuit diagrams for boards and power distribution, firmware
- Charging port of SK-2
- Rounding of one edge in the foot of SK-2, where the calculation shows 46 MPa

## Safety

- Both battery packs have 12 cells in series and 43 V. Use a protection board, a main fuse and an emergency stop. If you have never built a battery pack, buy one.
- Braking motors feed energy back. SK-2 is planned with a brake resistor at about 54 V, because the motors switch off at 60 V.
- Keep fingers away from ropes and pulleys when the power is on.
- If you press the emergency stop, the robot collapses. Hang it on a safety rope.
- Never charge it unattended.
