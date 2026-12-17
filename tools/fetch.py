"""Rehydrate the public model dependencies and optional public checkpoints."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
HF = "https://huggingface.co/rishabhguptajs/tinystories-10m-mlx/resolve/86fba2090969ae0d3194b57241bab6122ecde752/"
RELEASE = "https://github.com/Yeyito777/tinyme/releases/download/shelf-2026-12-17/"
V1 = ROOT / "tiny-v1"
UPSTREAM = {
    "tok.py": "8b3355824253a2a42eea2a70d7291927cca65f3ab91fa9253d594d4c09663235",
    "tokenizer.json": "0c2d1f1b830dd73ca40d7199c719005d6fc8c8836f9dc249631624d312d3452e",
    "config.json": "3281c72b9d1e2f00a6b4aa64a45a68d986f4ba0ff97aac03bb900426418ac866",
    "model.py": "16f27a6eaf7ab3a93755c7b9bc6314031a3e177c249ac619a1712f38c256258e",
}
GATED = "99aa8308466c808c12ddec19e834e045109d9a9b4016692721b6d17fbf8b4e67"


def install(path, expected, source):
    if path.exists():
        data = path.read_bytes()
    elif isinstance(source, bytes):
        data = source
    else:
        with urlopen(source, timeout=90) as stream:
            data = stream.read()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit(f"Digest mismatch for {path}. No file was overwritten.")
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        with path.open("xb") as f:
            f.write(data)
    print("Verified", path.relative_to(ROOT))
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoints", nargs="*", help="Subset of random-step0 english-1526 english chat")
    args = cli.parse_args()
    hashes = {}
    for line in (ROOT / "CHECKPOINTS.sha256").read_text().splitlines():
        digest, name = line.split()
        hashes[Path(name).stem] = digest
    if set(args.checkpoints) - hashes.keys():
        cli.error("Unknown public checkpoint")
    weights = V1 / "weights"
    for name, expected in UPSTREAM.items():
        data = install(weights / name, expected, HF + name)
        if name in ("tok.py", "tokenizer.json"):
            install(ROOT / "tiny-v2/stage" / name, expected, data)
    model = (weights / "model.py").read_text()
    pos = model.index("        return self.proj(y.transpose")
    gated = model[:pos] + """        if 'volume' in self:
            # Final-layer head 2, initially identical, bounded to [0, 2].
            gain=2*mx.sigmoid((x.astype(mx.float32)@self.volume.weight.T)+self.volume.bias)
            scaled=y[:,1:2]*gain[:,None,:,:].astype(y.dtype)
            y=mx.concatenate([y[:,:1],scaled,y[:,2:]],axis=1)
""" + model[pos:] + """
def gate(net):
    v=nn.Linear(320,1)
    v.weight=mx.zeros_like(v.weight)
    v.bias=mx.zeros_like(v.bias)
    net.blocks[5].attn.volume=v
    return net
"""
    for dest in ("tiny-v2/code/net2.py", "tiny-v3/code/model.py"):
        install(ROOT / dest, GATED, gated.encode())
    for key in args.checkpoints:
        name = key + ".safetensors"
        dest = weights if key == "random-step0" else V1 / "out"
        install(dest / name, hashes[key], RELEASE + name)


if __name__ == "__main__":
    main()
