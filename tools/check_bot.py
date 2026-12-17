"""Offline integration tests in a disposable directory with fictional messages."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
stage = root / "tiny-v2/stage"
model = root / "tiny-v1/out/chat.safetensors"
if not model.exists():
    raise SystemExit("Run python tools/fetch.py chat first.")
with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for f in [*stage.glob("*.py"), stage/"tokenizer.json"]:
        shutil.copy(f, work / f.name)
    shutil.copy(model, work / "me.safetensors")
    messages = work / "fictional.jsonl"
    messages.write_text(json.dumps({"content":"These seven words are only fictional test material."}) + "\n")
    env = {k:v for k,v in os.environ.items() if not k.startswith("TINYME_")}
    env["TINYME_MESSAGES"] = str(messages)
    for args in (["privacy.py"], ["-m","unittest","test_bot","test_guard","test_threads"]):
        subprocess.run([sys.executable, "-B", *args], env=env, cwd=work, check=True)
