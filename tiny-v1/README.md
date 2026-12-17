# Tiny v1

A 9,999,168 parameter GPT trained from a random MLX checkpoint, seed 4222972474. The tokenizer, network definition for MLX and inference utilities come from [TinyStories 10M MLX](https://huggingface.co/rishabhguptajs/tinystories-10m-mlx/tree/86fba2090969ae0d3194b57241bab6122ecde752). The original pretrained model was excluded from training. The starting checkpoint uses randomly initialized RMSNorm scales near 1, and tied token embeddings. See weights/random-step0.json for its hash.

## Public checkpoints

From the repository root run `python tools/fetch.py random-step0 english-1526 english chat`. Run `python chat.py` for the portable CPU version. The original Mac commands below describe the private installation. They are not installed by the public tools.

## Original Mac commands

- `tiny` runs the untrained control.
- `tiny-trained` runs the downloaded story model.
- `tiny-english` runs the general English checkpoint.
- `tiny-chat` runs the dialogue fine-tune.
- `tiny-me` runs the private personality checkpoint.

The three v1 commands take `--seed 123`, `--temperature 0.75` and `--complete "Once upon a time"`. Type `/reset` for a new exchange or `/quit` to exit. Text generation is local, stateless across launches, and limited to 256 tokens including the generated reply. In chat mode the program retains recent whole turns as space allows. It does not perform training or logging during chat.

## Data and training

Use a separate fresh checkout for retraining. The CUDA trainer resumes at chat if an English checkpoint is already in the output directory. In this checkout fetch **only** the starting weights from the root with `python tools/fetch.py random-step0`. Install the root requirements and PyArrow. Put the three source files below in `tiny-v1/data/` as `TinyStoriesV2-GPT4-train.txt`, `000_00000.parquet` and `train.parquet`. On Linux with a compatible CUDA PyTorch installation, run these commands from `tiny-v1/`.

```sh
python code/prepare.py
python code/pack.py
python code/train.py
python code/eval.py out/chat.safetensors
```

The [data manifest](DATA.sha256) identifies the original three source downloads and the four resulting training and validation arrays. Check from the data directory with `sha256sum -c ../DATA.sha256` after packing.

The MLX scripts use the original flat installation layout. The parent of the runtime's `v1/` folder contains the four fetched model and tokenizer files and `random-step0.safetensors`. Copy the console, fit and recall scripts into that runtime's `v1/` folder alongside the dialogue and English checkpoints. The private stage also needs your own local masked training and validation windows.


- Run code/prepare.py from this directory with the three public source files in data. The public inputs are [TinyStoriesV2-GPT4-train.txt](https://huggingface.co/datasets/roneneldan/TinyStories), [the first FineWeb-Edu 10BT sample shard](https://huggingface.co/datasets/HuggingFaceFW/fineweb-edu/tree/main/sample/10BT), and [SODA train.parquet](https://huggingface.co/datasets/allenai/soda). Only dialogue text from SODA is consumed. The web filter selects ASCII documents of 351 to 7999 characters with more than 70 whitespace-separated words. Exact duplicate records are removed per source. The data includes synthetic stories and dialogue from existing sources. No additional teacher was used.
- code/pack.py reserves separate validation records per source. Windows have 257 unsigned 16-bit IDs for 256 next-token targets, stride 256. Bit 15 suppresses the corresponding target. Windows can span document boundaries with an end-of-text separator. The training code uses full attention inside each causal window.
- code/network.py implements the Mac model in PyTorch with split-half RoPE. code/train.py consumes only the random weights and the four public .u16 files. It trains with batches of 64, bf16 activations, FP32 parameters, Muon for hidden matrices and AdamW for embedding and normalization. Peak learning rates are 0.02/0.003 for English and 0.004/0.00065 for chat. English predicts every token. Chat scores B replies and their terminating newlines, with A and B prefixes masked. Validation losses have different denominators across stages. Compare each stage only against its own initial loss.
- The optional code/personal.py reads an authorized local JSONL path from TINYME_MESSAGES. Set TINYME_OWNER and TINYME_PARTNER to the two usernames. Each row needs author.username, timestamp, type and content. Output goes under private/. It splits paired DM messages into sessions at gaps over 30 minutes and at excluded material. It removes links and common sensitive patterns heuristically, groups successive messages, and holds out 10% of sessions. It joins successive user messages with a pipe separator. Only B reply bodies and their newlines are targets. Initial user monologues and replies longer than 130 tokens are excluded. The other speaker's words provide context and can influence the weights.
- The Mac runs ~/.local/share/tiny/v1/fit_me.py for one pass over the private data using AdamW, 16 windows per step and peak LR 0.00012. It selects the lowest validation loss from four checkpoints. All private data and personality checkpoints should stay private. Filtering cannot guarantee that personal details will never be generated.

The original training used a temporary A10G. Provider-specific provisioning and access files are omitted.

## V1 results

| Stage | Training targets | Validation cross-entropy before | After |
| --- | ---: | ---: | ---: |
| English | 199,999,488 | 9.05474 | 2.11110 |
| Chat | 43,650,117 replies' tokens in 99,991,552 total | 1.74504 | 1.57232 |
| Me | 176,735 | 5.62828 | 3.93832 |

The private stage used 4,266 windows from the training split and 529 validation windows. The last checkpoint at step 267 had the lowest validation loss. The fixed puppy-name diagnostic got 0/20, 2/20 and 0/20 respectively. This is a narrow repetition test using two phrasings, not an overall intelligence score. See code/recall.py. The sampled output can be disjointed, repetitive, or offensive. Tiny Me uses temperature 0.67 by default, with a limit of three messages per reply. Tiny English and Tiny Chat use 0.78.

The public training log is [training.txt](training.txt). No personal checkpoint or private training windows are published.

## Early experiments

See [the V1 baseline and attention interventions](v2-eval/README.md) for the measurements that motivated V2. The [historical Discord client](stage/) is included for offline work only.
