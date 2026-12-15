"""Build one episode spec for publishing (--final), with the right builder:
parts -> build_multi.py, repeat -> build_hifz.py, otherwise build.py. Used by the GitHub Actions workflow.
Usage: python3 scripts/render.py episodes/x.json"""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = json.load(open(sys.argv[1], encoding="utf-8"))
tool = "build_multi.py" if "parts" in spec else "build_hifz.py" if "repeat" in spec else "build.py"
sys.exit(subprocess.run([sys.executable, str(ROOT / "scripts" / tool), sys.argv[1], "--final"]).returncode)
