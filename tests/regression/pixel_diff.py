"""Compare two renders:  --python pixel_diff.py -- A.png B.png [--min-changed N]"""
import json
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
a_p, b_p = argv[0], argv[1]
min_changed = int(argv[argv.index("--min-changed") + 1]) if "--min-changed" in argv else 200


def px(p):
    return np.array(bpy.data.images.load(p).pixels[:], dtype=np.float32).reshape(-1, 4)


d = np.abs(px(a_p)[:, :3] - px(b_p)[:, :3]).max(axis=1)
changed = int((d > 0.05).sum())
print("CHECK=" + json.dumps({"name": "alpha_render_differs_from_opaque", "ok": changed >= min_changed,
                            "changed_pixels": changed, "max_diff": round(float(d.max()), 3)}))
