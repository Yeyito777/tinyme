"""Offline integration tests in a disposable directory with fictional messages."""
from pathlib import Path
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--legacy", action="store_true", help="test the earlier V1 client")
legacy = parser.parse_args().legacy
stage = root / ("tiny-v1/stage" if legacy else "tiny-v2/stage")
model = root / "tiny-v1/out/chat.safetensors"
if not model.exists():
    raise SystemExit("Run python tools/fetch.py chat first.")
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    files = list(stage.glob("*.py"))
    if legacy:
        files.extend([root/"tiny-v1/code/network.py", root/"tiny-v1/weights/tok.py"])
    files.append(root/"tiny-v1/weights/tokenizer.json")
    for f in files:
        shutil.copy(f, work / f.name)
    shutil.copy(model, work / "me.safetensors")
    messages = work / "fictional.jsonl"
    messages.write_text(json.dumps({"content":"These seven words are only fictional test material."}) + "\n")
    env = {k:v for k,v in os.environ.items() if not k.startswith("TINYME_")}
    env["TINYME_MESSAGES"] = str(messages)
    tests = ["test_bot"] if legacy else ["test_bot", "test_guard", "test_threads"]
    for args in (["privacy.py"], ["-m", "unittest", *tests]):
        subprocess.run([sys.executable, "-B", *args], env=env, cwd=work, check=True)
