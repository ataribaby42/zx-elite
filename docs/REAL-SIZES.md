# Optional real sizes

`realsizes=no` is the default and preserves the reference tape exactly.
Build the smaller models with:

```bat
make.bat realsizes=yes verify=no
```

`build.bat` enables the option in every modified release command. Its reference
build explicitly keeps `realsizes=no verify=yes`. Other selected settings,
filenames and error handling are preserved.

| Property | Missile | Cargo canister |
|---|---:|---:|
| Linear model scale | 30% | 50% |
| Blueprint radius (near clipping and laser target size) | 40 -> 12 | 20 -> 10 |
| Dot-distance byte | 14 -> 4 | 12 -> 6 |
| Wireframe/dot boundary in coordinate units | 3584 -> 1024 | 3072 -> 1536 |
| Contact with the player | Original 296 when targeting the player; otherwise 40 | Scoop box 180 -> 90 |

Geometry magnitudes, face-test origins and finite detail thresholds are scaled
at assembly time. Values round to the nearest integer, with ties rounded up;
the byte-sized dot distance is quantized in steps of 256 coordinate units.
Threshold 31 means always visible and stays 31. Vertex signs, face references,
edge topology, normal shift, speed, energy, cargo, rewards and all other models
remain unchanged. Thus 30% is the requested scale before integer quantization.

Both missile proximity mechanisms remain unchanged: `HandleObjectContact`
retains the original player-contact radius independently of the smaller model
radius, and `UpdateMissileGuidance` retains its existing quarter-scale component
test (magnitude below 32) against other targets.

Only the cargo canister has its scoop distance halved. Capsules, alloy plates,
splinters and inert Thargons retain 180. The contact box uses strict comparisons
on all three coordinate magnitudes. Collection still requires fuel scoops and
the object below the player; full cargo holds and mission cargo retain the
original handling.

`src/real-sizes.asm` supplies scale constants and a compact contact macro inside
the original `$EA56..$EA93` region. It uses no extra persistent RAM and preserves
BC, IX and IY. Among the game's scoopable blueprints only the canister has zero
cargo flags; the check verifies this selection against all original blueprints.
The generated model include retains every size and named boundary, including
the compact Adder layout. Source regeneration uses
`tools/analyze_ship_blueprints.py` and `tools/bootstrap_sources.py`.

## Validation

```bat
make.bat
verify.bat
python tools/check_routines.py --only contact --only structures --only ai
make.bat realsizes=yes verify=no
python tools/check_real_sizes.py
make.bat ship=adder realsizes=yes verify=no
python tools/check_real_sizes.py
python tools/check_variant_relocation.py
python tools/check_build_options.py
build.bat
```

`check_real_sizes.py` checks 428 model bytes against independently calculated
expectations, 6,870 contact cases across all 19 blueprint types, the actual
dot/model branch at both new boundaries, 50 existing cargo/mission/failure-path
scenarios plus collection at 89/90/91 units, original missile guidance scenarios,
and the exact proximity-component limits. It executes assembled Z80 code with
`assets/zxspectrum48k.rom` in the ZX Spectrum 48K simulator. Its report is
`build/real-sizes-check/verification.json`.

The option matrix checks both values, strict verification rejection, disjoint
code regions and combinations with other options. Model changes are applied to
their named blueprints in each ship layout, because Adder relocates those tables.
