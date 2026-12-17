"""A CPU terminal for the public tinyme checkpoints."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

import torch

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tiny-v1/code"))
sys.path.insert(0, str(ROOT / "tiny-v1/weights"))
from network import Tiny
try:
    from tok import BPE
except ModuleNotFoundError:
    raise SystemExit('First run python tools/fetch.py chat')


def load(key):
    folder = "weights" if key == "random-step0" else "out"
    filename = key + ".safetensors"
    path = ROOT / "tiny-v1" / folder / filename
    if not path.exists():
        raise SystemExit(f"First run python tools/fetch.py {key}")
    hashes = {name: digest for digest, name in
              (line.split() for line in (ROOT / 'CHECKPOINTS.sha256').read_text().splitlines())}
    if sha256(path.read_bytes()).hexdigest() != hashes[filename]:
        raise SystemExit(f"Unexpected checkpoint digest for {key}")
    model = Tiny(str(path)).eval()
    if sum(p.numel() for p in model.parameters()) != 9_999_168:
        raise ValueError("Unexpected model size")
    return model, BPE.load(ROOT / "tiny-v1/weights/tokenizer.json")


@torch.inference_mode()
def generate(model, tok, prompt, budget, temperature, stop_at_newline):
    ids = [tok.eot] + prompt[-(255-budget):]
    generated = []
    for _ in range(budget):
        scores, tokens = model(torch.tensor([ids]))[0, -1].topk(40)
        ix = torch.multinomial((scores / temperature).softmax(0), 1).item() if temperature else 0
        token = tokens[ix].item()
        if token == tok.eot:
            break
        generated.append(token)
        ids.append(token)
        if stop_at_newline and b'\n' in tok.vocab[token]:
            break
    answer = tok.decode(generated)
    if stop_at_newline:
        answer = answer.split('\n', 1)[0]
    return ''.join(c for c in answer if c.isprintable() or c == '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default='chat', choices=['random-step0', 'english-1526', 'english', 'chat'])
    parser.add_argument('--temperature', default=.78, type=float)
    parser.add_argument('--seed', type=int)
    parser.add_argument('--complete', help='Continue a passage once and exit')
    args = parser.parse_args()
    if not 0 <= args.temperature <= 5:
        parser.error('temperature must be between 0 and 5')
    torch.set_num_threads(2)
    model, tok = load(args.model)
    if args.seed is not None:
        torch.manual_seed(args.seed)
    if args.complete is not None:
        print(args.complete + generate(model, tok, tok.encode(args.complete), 128, args.temperature, False))
        return
    history = []
    print(f"Tinyme · public {args.model} · /reset or /quit")
    while True:
        try:
            message = input('you   ' if sys.stdin.isatty() else '').strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message:
            continue
        if message in ('/quit', '/exit'):
            break
        if message == '/reset':
            history.clear()
            continue
        current = tok.encode('A: ' + message + '\nB:')
        if len(current) > 182:
            current = tok.encode('A: ...') + current[-176:]
        while history and sum(map(len, history)) + len(current) > 182:
            history.pop(0)
        prompt = sum(history, []) + current
        answer = generate(model, tok, prompt, 72, args.temperature, True).strip()
        print('tiny ', answer or '…', flush=True)
        history.append(current + tok.encode(' ' + answer + '\n'))


if __name__ == '__main__':
    main()
