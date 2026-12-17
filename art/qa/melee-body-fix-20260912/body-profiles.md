# Measured body hulls, 2026-09-12

Measured exact evaluated vertices from 40 current canonical Blender sources in all 640 exported poses. No source edits or rendering. Frames 0–7 walk, 8–15 attack. All faction envelope differences are zero.

Runtime anchor is source pixel x=128. Values are positive distances behind/in front of this anchor in world pixels. Both source factions face right; runtime enemy flip swaps screen left/right. These are fixed conservative body envelopes; weapon/arm/soft cloak silhouettes may cross them intentionally.

| Unit | Raw rear | Raw front | Suggested rear | Suggested front | Rear extreme | Front extreme |
|---|---:|---:|---:|---:|---|---|
| archer | 10.72 | 17.90 | 12 | 19 | frame 5 Leather boot | frame 4 Boot sole.001 |
| ballista | 35.47 | 31.45 | 37 | 33 | frame 0 Wheel iron tyre | frame 0 Wheel iron tyre.003 |
| cannon | 29.01 | 16.87 | 31 | 18 | frame 0 Gun carriage tail | frame 3 Iron wheel rim.001 |
| cavalry | 34.10 | 36.28 | 36 | 38 | frame 6 Mount knee | frame 12 Velvet muzzle |
| clubman | 10.88 | 18.06 | 12 | 20 | frame 5 Leather boot | frame 4 Boot sole.001 |
| dino-rider | 53.08 | 41.47 | 55 | 43 | frame 2 Sculpted tapering reptile tail | frame 12 Dinosaur cranium |
| duelist | 11.94 | 19.15 | 13 | 21 | frame 5 Leather boot | frame 4 Boot sole.001 |
| grenadier | 11.49 | 17.90 | 13 | 19 | frame 6 Field pack | frame 4 Boot sole.001 |
| knight | 33.82 | 36.28 | 35 | 38 | frame 6 Mount knee | frame 12 Velvet muzzle |
| laser-soldier | 12.21 | 19.30 | 14 | 21 | frame 6 Back power cell | frame 4 Boot sole.001 |
| mech | 24.54 | 27.27 | 26 | 29 | frame 0 Heat exchanger collar | frame 4 Foot toe edge.001 |
| musketeer | 12.31 | 18.06 | 14 | 20 | frame 13 Sweeping felt hat brim | frame 4 Boot sole.001 |
| plasma-trooper | 11.79 | 18.37 | 13 | 20 | frame 6 Back power cell | frame 4 Boot sole.001 |
| rifleman | 11.52 | 18.68 | 13 | 20 | frame 6 Field pack | frame 4 Boot sole.001 |
| slinger | 10.27 | 17.43 | 12 | 19 | frame 5 Leather boot | frame 4 Boot sole.001 |
| sniper | 12.76 | 17.77 | 14 | 19 | frame 14 Field pack | frame 3 Sniper padded knee protector.001 |
| spearman | 10.57 | 17.74 | 12 | 19 | frame 5 Leather boot | frame 4 Boot sole.001 |
| super-heavy | 25.96 | 25.43 | 27 | 27 | frame 10 Titan rear heat sink fin.002 | frame 3 Titan overlapping knee shield.001 |
| swordsman | 11.33 | 18.52 | 13 | 20 | frame 5 Leather boot | frame 4 Boot sole.001 |
| tank | 43.92 | 37.67 | 45 | 39 | frame 6 Animated individual track shoe.015 | frame 6 Animated individual track shoe.081 |

Suggested envelope is ceil(measured extreme + 1 world pixel) on each side. The one-pixel allowance covers edge antialiasing and conservative fixed-envelope use; it is an explicit design margin, not a measurement. The opposing front/front minimum sums front extents. Friendly leader/trailer spacing sums trailing front and leading rear. Do not sum rear/front for opposing units.

Geometry selection is explicit and reproducible in measure-body.py and selectedMeshes/excludedMeshes in body-projection.json. No global alpha bounding box was used. Mount tails count as anatomy; dinosaur front forelimbs do not. Mechanical arms and barrels excluded, tank chassis/turret/tracks included; cannon carriage/tail/wheels and ballista bed/support/wheels included. Static hull does not include projectile reception or effective weapon range.

All source and sheet SHA-256 values and each frame extrema/object names are in body-projection.json. Source meshes are evaluated with their saved rig and object animation using the exact regular exporter sampling function. Source files were only opened and read, never saved.