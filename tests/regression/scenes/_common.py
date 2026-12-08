"""Shared prelude for regression scene scripts (run inside Blender: `... --python x.py -- --out DIR`)."""
import argparse
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(SKILL / "scripts"))


def out_dir() -> Path:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    p = Path(ap.parse_known_args(argv)[0].out).resolve()
    p.mkdir(parents=True, exist_ok=True)
    return p


def emit(tag: str, obj) -> None:
    print(f"{tag}=" + json.dumps(obj, ensure_ascii=False))
