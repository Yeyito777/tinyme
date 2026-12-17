# tiny-me v2 • 15 December 2026

The last deployed version used a personal checkpoint. This archive includes the [Discord client](stage/README.md), training scripts, synthetic curricula and evaluations. Run `python tools/fetch.py` in the repository root to reconstruct the MLX module and restore the tokenizer. The personal model and its training examples remain private.

## Model

The selected model is an ordinary 9,999,168 parameter, 6-block, 320-wide causal Transformer with 5 heads per block, RoPE, QK normalization, GELU, RMSNorm, tied embeddings, 8192 BPE tokens and a 256-token window. No scripted answer lookup or extra model at runtime.

Continued from our own v1 chat checkpoint trained from random initialization. All new training ran in MLX on the Mac. There was no cloud GPU or external model inference. The curricula contain manually authored, programmatically combined examples including persona lines, casualized SODA dialogues, and masked private DM windows reused from v1. Synthetic examples added preferences including Minecraft and Teto. These are creative choices and do not establish the owner's actual opinions. No live Discord messages were collected.

## Runs

The selected path is base → plain → focus → voice → deep. It used 17,923,584 sequence slots including padding and replays, with 4,657,812 supervised tokens. The separate gate experiment branches off base. Both branches used the same data order and optimizer settings. The gate scaled layer 6 head 2 with a 321-parameter learned sigmoid and scored 29/144 on development word checks versus 33/144 for plain. No compelling improvement, so the regular architecture continued. The final development result was 56/144. Development scores are tuning feedback.

Reproduction uses existing v1 inputs and Python environments. The source generators live under code/. Create data/ locally, run skills.py, contrast.py, casual.py, social.py, refine.py, voice.py and deepen.py from this directory using their code/ paths. The casual generator needs the public SODA source from the V1 run. A personal reference in the synthetic voice template is generalized here. The original packed arrays are excluded. Run code/pack.py from this directory with source names in the original invocation groups (skills contrast, then casual, social, refine, voice and deep each separately). The original source files are the matching data/*.jsonl. Mac fit.py reads those packed arrays and ../v1/me{,-val}.u16 and ../v1/chat.safetensors. Run from ~/.local/share/tiny/v2 with ../env/bin/python fit.py and arguments base, plain base, focus plain, voice focus, deep voice. The optional alternative is gate base. Omit the commas in shell commands. Keep private checkpoints and data off public services.

## Evaluation

| Test | v1 | v2 |
| --- | ---: | ---: |
| Familiar puppy names | 0/20 | 10/20 |
| Familiar colors | 0/20 | 20/20 |
| Familiar days | 0/14 | 8/14 |
| Familiar word repetitions | 0/20 | 20/20 |
| Familiar choices | 2/20 | 20/20 |
| Independent new wording and words | 3/100 | 24/100 |
| 496 held-out DM replies, true prompt preferred over swapped | 57.5% | 60.3% |

Familiar cases in code/check.py and the private run log use the Discord inference stack offline and count target words in sampled replies. Similar prompts were trained. The separate eval/final.jsonl was written independently and unseen until weights were frozen. No normalized full prompt overlap was found against the seven generated training files. Results using Mac testmodel.py, seed 1758, raw 48-token samples at temperature 0.67 before Discord cleanup, one sample per case, require an accepted word and no rejected word. Of 20 per category v2 hit 4 copy, 8 preference, 5 recall, 5 update, 2 roles. V1 hit only 3 preference. These are narrow word checks, neither a human preference study nor a proof of general comprehension. The DM swap test reused the same development split across runs. The small improvement is uncertain. Voice imitation is still subjective. Expect wrong answers, repetition, poor arithmetic, and confusion with roles or novel wording.

## Serving and privacy

Both clients share turn framing, trimming, a private phrase filter, duplicate suppression, up to three message segments, temperature 0.67 and top 40. The bot isolates by Discord channel/thread, person and reply ancestry. Unknown branches start empty. /forget clears the current channel, /ask runs independently. A restart clears in-memory interactions. All 14 offline tests passed, including real-weight mock Discord events and checking the new index includes the old hashes. The live service reconnected and registered its commands. No test messages were posted.

This model has learned from personal conversations. Both clients reject exact normalized seven-word matches and five-word matches of at least 24 characters against the source index, plus some sensitive patterns. Heuristics cannot guarantee privacy or catch arbitrary names and paraphrases. Keep weights and phrase hashes private. See the [stage guide](stage/README.md) to exercise the public code with synthetic inputs.
