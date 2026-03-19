from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "references"

REPO_MAP = {
    "vidi": "https://github.com/bytedance/vidi.git",
    "ShotBench": "https://github.com/Vchitect/ShotBench.git",
    "VideoDeepResearch": "https://github.com/yhy-2000/VideoDeepResearch.git",
    "TEMPLE": "https://github.com/lscpku/TEMPLE.git",
    "CineTechBench": "https://github.com/PRIS-CV/CineTechBench.git",
    "VBench": "https://github.com/Vchitect/VBench.git",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Clone reference repos into references/")
    parser.add_argument("--depth", type=int, default=1)
    args = parser.parse_args()

    REFERENCES.mkdir(parents=True, exist_ok=True)
    for name, url in REPO_MAP.items():
        dst = REFERENCES / name
        if dst.exists():
            print(f"skip {name}")
            continue
        subprocess.run(["git", "clone", "--depth", str(args.depth), url, str(dst)], check=True)
        print(f"cloned {name}")


if __name__ == "__main__":
    main()
