# tinyme

Can a language model with ten million parameters hold a conversation, follow a change of mind, and pick up one person's speaking style?

**Shelved on 17 December 2026.** V2 was the last version used for chat. The V3 study tested whether predicting a representation of the next reply would help the model follow a conversation. It helped on a few familiar patterns. The improvement on new conversations was too small to adopt.

[Download the interactive report](https://github.com/Yeyito777/tinyme/releases/download/shelf-2026-12-17/public.html) · [Get the four public checkpoints](https://github.com/Yeyito777/tinyme/releases/tag/shelf-2026-12-17) · [Resume the project](RESUME.md)

## Chat locally

Use Python 3.11 or 3.12 in a fresh environment. The public chat model runs on CPU. The downloader verifies every file against pinned SHA-256 digests. After setup, chat runs offline.

```sh
git clone https://github.com/Yeyito777/tinyme.git
cd tinyme
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/fetch.py chat
python chat.py --seed 42
```

Type `/reset` to clear the conversation or `/quit` to exit. The terminal keeps history in memory. Try the same prompt at different points in training with the following commands.

```sh
python tools/fetch.py random-step0 english-1526 english
python chat.py --model random-step0 --temperature 0 --complete "Once upon a time"
python chat.py --model english --temperature 0 --complete "Once upon a time"
```

All four downloadable models precede personalization. Each file is about 40 MB. The public chat model can be repetitive, confidently wrong or inappropriate. It has no tools or access to Discord.

## Inside the project

The decoder has **9,999,168 parameters**, six layers, five attention heads, width 320, a 256-token context and an 8,192-piece byte BPE vocabulary. It uses rotary positions, RMSNorm, QK normalization, GELU and tied input and output embeddings.

| Stage | What happened | Files |
| --- | --- | --- |
| V1 | Started from random weights, trained on English, then dialogue. A separate private pass adapted the voice. | [Training and validation](tiny-v1/README.md) · [PyTorch model](tiny-v1/code/network.py) · [Early interventions](tiny-v1/v2-eval/README.md) |
| V2 | Continued training with conversational examples, corrections, role binding, and personal replay. Added branching conversations in Discord. | [Curricula and evaluation](tiny-v2/README.md) · [Bot](tiny-v2/stage/README.md) |
| V3 | Compared ordinary continuation with JEPA-style objectives and controls. The 91 completed runs include 29 pilots, 35 main runs and 27 follow-ups. | [Study](tiny-v3/README.md) · [Protocol](tiny-v3/PROTOCOL.md) · [Results](tiny-v3/results/) |

## What the experiment found

On 376 pairs of fictional conversations, a detail changes which word the reply should include. Both answers must pass. With greedy decoding, ordinary training scored **3.05%** and the selected JEPA variant **4.26%**. The gain was 1.21 percentage points, with a 95% bootstrap interval from −0.47 to +3.25. The predeclared target was five points. On 128 fresh chats, blind AI ratings gave no clear advantage to the longer or dialogue-heavy JEPA variants.

![Summary of the controlled comparisons and word forecast checks](tiny-v3/report/tinyme-v3.png)

Open [public.html](tiny-v3/report/public.html) locally to explore the two word tests. It shows which candidate words occurred in the outputs, with the synthetic prompts and five runs. The public results include scores for additional models and tests. They omit free-form output logs from personalized checkpoints.

### Verify the results without training

From a checkout with NumPy installed, run `python tools/check_results.py`. It checks the recorded candidate flags, all 30,080 displayed outcomes and the paired bootstrap. After running `python tools/fetch.py`, these tests also work without private inputs.

```sh
python tiny-v3/tests/check_offline.py
python tiny-v3/tests/check_replication.py
python -m unittest discover -s tiny-v2/stage -p test_threads.py
```

## Scope and attribution

The original MLX model definition, tokenizer code and vocabulary come from [TinyStories 10M MLX at the pinned revision](https://huggingface.co/rishabhguptajs/tinystories-10m-mlx/tree/86fba2090969ae0d3194b57241bab6122ecde752). The fetch script retrieves these files from the source and reconstructs the experimental gate. Tinyme's training began with random weights. The public corpora were [TinyStories](https://huggingface.co/datasets/roneneldan/TinyStories), [FineWeb-Edu](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu) and [SODA](https://huggingface.co/datasets/allenai/soda). See the source pages for their terms and [method references](tiny-v3/notes/verification/references.md) for the research background.

Personal messages, replay windows, phrase hashes, personalized checkpoints, service credentials, deployment IDs, raw third-party corpora and avatar media are excluded. These inputs are unnecessary for the public chat demo and score checks. Repeating the personalized training exactly requires the private local workspace.
