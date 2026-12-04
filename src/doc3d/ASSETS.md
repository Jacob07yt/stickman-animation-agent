# 3D assets used by the reconstruction engine

Downloaded by `src/doc3d/fetch_assets.sh` into `assets/vendor/` (gitignored), from the three.js example library
(github.com/mrdoob/three.js, tag r169, `examples/`). They are not committed to this repository.

| File | What | Origin / licence |
|---|---|---|
| `Xbot.glb` | Grey mannequin, animations: idle, walk, run, sneak_pose, agree, headShake, sad_pose | Mixamo character via the three.js examples. Mixamo characters and animations are royalty-free for use in projects, including commercial video; do not redistribute the raw files. |
| `Soldier.glb` | Realistic figure, animations: Idle, Walk, Run | Mixamo character via the three.js examples (same terms). |
| `*_1k.hdr` | Sky / lighting environments (venice_sunset, royal_esplanade, quarry_01, blouberg_sunrise_2, moonless_golf) | Poly Haven HDRIs, CC0, via the three.js examples. |

Everything else (buildings, streets, vehicles, props, textures) is generated in code by `src/doc3d/engine.js`.
