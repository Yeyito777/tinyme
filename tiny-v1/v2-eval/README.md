# Tiny-me v1 baseline for v2

The Discord and Mac tiny-me checkpoints share SHA-256 bde9c5364b7c0a2ae94e96765e9b1e1b2658a6a11b8e108b4a09c7602454fcd7. No messages were sent and no model was retrained. The private split was already used for checkpoint selection. Treat these as development diagnostics and reserve a new untouched set for v2.

## Reply behavior

The scripts sample.py and compare.py used the original [V1 client](../stage/) offline. This archive points them to the relative stage directory. They require the private V1 checkpoint, held-out windows and phrase index. The two mac-*.sh scripts run on the Mac from the existing v1 directory. Keep the checkpoints and private examples local. Raw output logs are omitted.

Each test in sample.py uses two fixed seeds per item, the same deployed Discord sampler and privacy checks, and fresh context. Score a hit when the required word occurs in the response. Either offered option counts as a hit for choice, including when both appear. For recall the fact and answer are separated by one supplied acknowledgment. These small, templated tests diagnose how the model uses details. They cannot establish overall intelligence or a literal inability to remember.

| Test | Tiny-chat | Tiny-me |
|---|---:|---:|
| Puppy name | 1/20 | 0/20 |
| Favorite color | 2/20 | 0/20 |
| Planned day | 0/14 | 0/14 |
| Say a supplied word | 2/20 | 0/20 |
| Mention an offered option | 14/20 | 2/20 |

Greedy decoding on the Mac also scored zero on the final personal checkpoint for name, color and copy. The chat checkpoint was already weak on these tasks.

## Response relevance

compare.py fixes the actual reply and measures whether the model gives it higher probability after the original incoming message than after a different, roughly length-matched message. It holds preceding history fixed, limits input to 182 tokens plus EOT, and uses mean negative log likelihood on reply tokens including the newline. Examples contain 3–64 reply tokens and incoming prompts up to 90 tokens including labels. Each example uses one swapped prompt. There can be multiple examples per session. Many replies fit several prompts, especially in informal chats.

On 496 held-out DM examples, the correct prompt won 52.4% for chat and 57.5% for me. The tiny-me mean loss was 4.016 on correct prompts and 4.045 on swapped prompts. The big gain in predicting the form of replies coexists with a small preference for matching the actual incoming message. On 498 public SODA dialogue examples the corresponding results were 97.0% for chat and 92.2% for me. The public examples are often much more explicit than casual DMs.

## Voice

mac-style.sh sampled one reply per context for the last target in 400 randomly selected private validation windows at temperature 0.67, top 40. To reduce length bias, the comparison below clips references to 72 tokens and three message segments. These are raw generations before Discord filtering. A question mark is a proxy for asking questions, not a semantic assessment.

| Feature | Actual | Tiny-me |
|---|---:|---:|
| Median word count | 7 | 5 |
| Contains a question mark | 12.2% | 4.3% |
| Opens lowercase | 70.3% | 37.5% |
| Multiple message segments | 57.5% | 71.0% |
| Contains I, me or my | 35.2% | 49.7% |

## V2 priorities

1. Establish reliable short-context answers on a broad informal chat base. Train prompts with details that change the answer, including corrections, follow-ups and conversational choices. Include casual, lower-case, short and multi-message examples.
2. From the same base checkpoint, compare personal-only training with mixed general conversation and personal examples. Select for relevance, detail use and voice together. Compare personal replies blind on new held-out sessions. Check whether actual opinions and tone carry across situations. One DM relationship cannot establish a general persona.
3. Keep reply threads separate on Discord. The current channel-wide history mixes people and truncates midway through turns. Test the raw model and the bot separately. Keep privacy regressions in the test suite without exposing examples.
4. Run the same probes before spending on a larger model. Use fresh variants and hold out prompts by template. Adding more context alone cannot rescue facts already present in a short prompt.

## Direct intervention pilot

All runs used temporary offline copies of the weights. No gradients, weight saves or changes to the serving process. Synthetic prompts use six templates and ten single-token values per template. Results are exploratory.

- binding.py compares full-vocabulary predictions with and without an answer stem. Candidate-centering identified 59/60 values, but controls.py still recovered 56/60 with the question replaced by an unrelated one. This measures sensitivity to words in the input, not understanding.
- intervene.py zeroes or doubles the contribution of each attention head at the next-token position before the output projection. Select using mean log probability of the correct token on colors, names and places. Doubling block 6 head 2 (one-based) raised top-1 completion from 15/30 to 23/30 on pets, food and objects with the beginning of the answer provided. The split tests category transfer within these templates only.
- transfer.py compares baseline vs that fixed change on greedy generation with no answer stem. Exact word mentions within 18 generated tokens before newline rose from 0/60 to 9/60. Seven of the nine were objects. Repetition and role reversals persisted. For two facts, with an answer stem supplied, the speaker's value outranked the friend's on 58/120 before and 59/120 after. Each position tested with ten matched pairs per group. An intervention that increases copying can amplify the wrong word too.
- Suggested next test under the same 10M budget: generate paired examples with identities, values and order changed independently, plus unrelated questions and corrections. Compare ordinary training to the same data with a learned gate on the selected head. Evaluate novel templates, wrong-person copying, free replies, held-out DM relevance, voice and privacy.
