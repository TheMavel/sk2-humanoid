# Simulation

## Using the URDF

`sk2/urdf/sk2.urdf` and `sk2-mini/urdf/sk2_mini.urdf`, units m, kg, rad, N m. The meshes are simplified for display. Do not print them.

- 22 revolute joints: waist yaw and pitch, and per side hip yaw, roll and pitch, knee, ankle pitch and roll, shoulder pitch, roll and yaw, elbow.
- Head, forearm rotation and fingers are fixed.
- `effort` is the **peak** torque at the joint. The continuous torque is about 30 to 40 % of it.
- **Ankle:** two motors move each foot through crossed ropes. Their sum gives pitch, their difference gives roll. The URDF shows pitch and roll as separate joints, so limit both motors together in your controller.
- Ropes are not modelled. Their elasticity and friction are missing.
- Only the soles have collision shapes.

## Results of my own simulation

The controller tracks scripted motions with a whole-body QP and keeps the balance. Motor limits are respected for every single motor. The code is in [`source/sk2/sim`](../source/sk2/sim) and [`source/mini/sim`](../source/mini/sim).

| | SK-2 Mini | SK-2 |
|---|---|---|
| Walking speed | 0.49 m/s | 0.75 m/s |
| Average and peak power while walking | 69 W, 396 W | 170 W, 365 W |
| Strongest motor while walking | knee, 96 % of its continuous torque | hip pitch, 95 % |
| Steps | 3 × 7 cm | 3 × 17 cm |
| Lifting | 1.1 kg | 3 kg |
| Jump height of the feet | 1.7 cm | 7 cm |
| Motions with wrong weights, friction or sensor values | 44 of 44 runs worked | all 11 motions worked with weights up to 15 % wrong |

Pushes while walking, each for a tenth of a second and from four directions:

| | Caught |
|---|---|
| Mini, 11 N | 15 of 16 |
| Mini, 21 N | 12 of 16 |
| Mini, 32 N | 8 of 16 |
| SK-2, 30 and 60 N | 30 of 32 |
| SK-2, 90 N | 10 of 16. A push of 90 N to the left always throws it over |

## Limits

- The robot plays fixed motions and only keeps its balance by itself. It does not see stairs, chairs or boxes.
- The small servos for head, forearms and hands follow the script and are not simulated.
- Boxing and the standing scale push some motors over their continuous limit for a moment. On SK-2 this also happens when it kicks the ball.
- Getting up from the floor, running and walking downstairs were not simulated.
- Play in the joints and stretch of the ropes are missing. Both will make the real robot worse than this.
