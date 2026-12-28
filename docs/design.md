# Design

How the two robots work, why they look like this, and what is assumed. All values are calculated.

## Principle

- **Rope loop.** Every rope joint has one closed rope. It runs around a small pulley on the motor and a large pulley on the joint. Turning the motor one way pulls one half of the rope, turning it back pulls the other half.
- **Heavy parts near the hips.** Light limbs need less torque to swing. The knee and calf motors sit in the thigh.
- **Two crossed calf ropes.** They run over pulleys on the knee axle and cross on the way to the foot. Both motors together move the foot up and down, the difference between them tilts it sideways.
- **Grown bones.** A topology optimisation (SIMP) removes material where no force flows. The rope forces between motor and joint are load cases of their own. The final shape, including all grooves for cables and ropes, was checked again for stress.
- **Ribs and sternum carry no calculated load.** They protect battery and computer and could later hold a soft skin.

## SK-2, 1.70 m

- **Motors:** 7 RobStride 02 (hips, knees, waist), 15 RobStride 00 (hip yaw, calves, shoulders, elbows, waist yaw), 19 Feetech ST3215 (forearms, wrists, fingers, neck).
- **Shoulder:** the motor for lifting the arm sideways sits in the chest under the shoulder blade. Its rope runs through the hollow shoulder axle and over two small pulleys into the joint ball.
- **Arm spring:** one steel spring per arm sits in the chest. It takes about two thirds of the load when the arm reaches forward. It does not help sideways.
- **Hands:** four fingers and a thumb with five servos per hand. The finger ropes run in 2 mm PTFE tubes.
- **Shoulder girdle:** collarbone, shoulder blade and shoulder roof are one bone, screwed to the sternum, the back and the joint socket.
- **Electronics:** four vertebrae carry one circuit board each, two more sit in the pelvis. Seven CAN lines, at most four RobStride motors per line at 500 Hz.
- **Battery:** 12S, 43 V, 430 Wh in the chest.

## SK-2 Mini, 90 cm

The Mini is drawn from scratch, not scaled down.

- **Motors:** 14 RobStride EduLite 05 (legs, trunk), 14 Feetech ST3215 (arms, hands, neck).
- Four of the six motors per leg sit in the thigh, two in the pelvis. There is none in the shin.
- The arm servos sit directly in the joints. One servo closes the whole hand, three small rockers spread the pull over the fingers, and an elastic cord opens it again.
- The servos are solid inside, so the arm cable runs outside the shoulder in a loop.
- **Battery:** 12S1P from 18650 cells, 43 V, 130 Wh, fixed behind the ribs.

## What was tried and dropped

- **One motor per muscle** (first version): 111 motors for the big robot. Rope loops brought it down to 41.
- **Biceps and triceps ropes outside the arm.** They would cut through the shoulder when the arm goes up sideways.
- **Elastic cords on knee and hip.** The simulation looked good, but the cords that fit into the drawing only give about 7 Nm of the 38 Nm that were assumed.
- **Lower battery.** Moving it to the belly would lower the centre of mass by only about 1 cm.

## Calculated strength

| | Highest stress in the final shape |
|---|---|
| SK-2 thigh | 17.3 MPa |
| SK-2 shin | 13.4 MPa, bends by 17 mm |
| SK-2 rib cage | 8.0 MPa, bends by 10 mm |
| SK-2 foot | 46 MPa peak at one edge. Round it off or make it thicker |

Printed PETG is weaker between the layers than along them. This is not in the numbers.

## Assumptions

- Losses and rotor inertia of the RobStride motors, dimensions of the RobStride 00
- Continuous torque of the ST3215 is one third of its stall torque
- Rope drives lose 8 %. Friction of steel on PTFE 0.10, pulleys 0.02
- 8 % extra weight on printed parts for bearings and screws
- 85 % of the battery is usable
- Computer, cameras and boards need 20 W (Mini) and 25 W (SK-2)

## Known tight spots

- SK-2: connectors at "hip yaw" and "upper arm yaw" have only 0.2 mm of clearance. The arm cable touches the hollow shoulder axle slightly.
- SK-2: servo cables touch the printed servo holder by 0.3 mm.
- SK-2: from 35° sideways the thigh hits the hanging hand.
- Mini: the cable loops at hips and arms are right at their bending limit.
