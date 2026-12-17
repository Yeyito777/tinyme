# Original private lab procedure

> This notebook records the owner's environment at the pause. Paths and commands below describe the original full experiment. They require private files excluded from GitHub. To check the published evidence on its own, use `python tools/check_results.py` from the repository root. See [public study notes](README.md). The stage applications and the lab were separate installations. The retained comparison weights permit offline chat but reproducing other runs requires retraining.

## Original layout

The report and the terminal comparison can be read without rerunning training. The private experiment lives at `~/Workspace/research/tiny-v3` on the research host. MLX training and inference run from `~/.local/share/tiny/v3lab` on the Mac. The latter uses the existing Python environment `../env/bin/python`, tokenizer and v2 weights in its parent directory.

## Try the chat comparison

Run `~/.local/share/tiny/v3lab/compare.command`. It shows the first paired ordinary and JEPA checkpoints alongside v2, with the names randomly assigned to A, B and C. Use `/reveal` to see which is which. Each model sees the same human messages and its own replies. Use `/same oh really` to set the last assistant turn to that exact text in all three histories, or `/reset` to clear them. The program makes no network calls and writes no conversations. The weights learned from private exchanges and should stay private. The normal `tiny-me` command and bot still load v2.

To reproduce the motivating example, run the following locally.

```sh
~/.local/share/tiny/v3lab/compare.command --named --greedy --demo
```

## Inspect the recorded evidence

- `PROTOCOL.md` and `notes/protocol.sha256` give the decision rule from before the pilots.
- `notes/FREEZE.md`, `notes/plan.json` and `notes/freeze.sha256` specify the held-out comparison and effective run order. `notes/frozen-utc` records when the design was finalized. `notes/sealed.sha256` identifies the four evaluation sets.
- `results/summary.json` contains absolute scores, paired seed differences and the family-clustered bootstrap. `results/verified.json` is the independent re-score and integrity check.
- `results/judgement.json` contains two blinded ratings for each prompt–reply combination summarized across the panels. The randomization and the raw anonymous rating files are under `judging/`.
- `results/extras.json`, `results/intent-summary.json` and `results/cues.json` separate explanatory diagnostics from the adopted decision rule. The held-out single-word tests include answers other than repeat requests. They also ask about role, order, revisions, logical scope and distracting turns.
- `results/long.json`, `results/dialogue.json` and `results/sensitivity-judged.json` cover the additional tests after the main design freeze. They cannot undo prior exposure to the prompts.
- `results/<run>.json` records initialization, example stream hash, exact supervised token count, timing and optimization trace. `results/test-<run>.json` holds outputs on fictional tasks and aggregates on private held-out comparisons. Old private validation texts are never saved there.

## Recompute the summaries on the research host

These commands use existing evidence. They only write derived analysis files. The phrase filter from v2 must be present to run the integrity check. The syllable check reads a local copy of the pronunciation data from `cmudict` 1.1.1.

```sh
cd ~/Workspace/research/tiny-v3
umask 077
export OPENBLAS_NUM_THREADS=1
sha256sum --quiet -c notes/freeze.sha256
python3 tests/check_offline.py
python3 code/stats.py
python3 code/explain.py
python3 code/judging.py grade
python3 code/intent_summary.py
python3 code/cue_summary.py
python3 code/private_results.py
python3 code/forecast_summary.py
python3 code/alternatives_summary.py
python3 code/patching.py
python3 code/concentration.py
python3 code/fresh_summary.py
python3 code/lower_summary.py
python3 code/twoacts_results.py
python3 code/verbs_results.py
python3 tests/check_replication.py
python3 code/newchat_grade.py grade
python3 code/longstats.py
python3 code/split_summary.py
python3 code/warm_summary.py
python3 code/extra_judge.py stats
python3 code/extra_judge.py grade
python3 -B code/verify_analysis.py --final
python3 -B code/verify_extra.py
python3 report/build.py
python3 report/check_export.py
python3 report/verify.py
python3 report/poster.py
```

The report uses the standard library and NumPy. The layout checks and poster use Playwright with a local Chromium installation. The browser check exercises the run selector, cases, scoring modes, example jumps and phone and desktop layouts. The export check compares every displayed reply with its scored file.

## Run a fresh training cell on the Mac

Use a fresh sibling directory under `~/.local/share/tiny` with a copy of the lab's `code`, `notes`, `corpus`, `dev`, `tests`, `sealed` and `PROTOCOL.md`. Keep the existing experiment intact. Create empty `models` and `results` directories there. The synthetic data and the cached replay are already tokenized. The replay contains private training tokens. Keep directories at mode 700 and files at 600.

```sh
umask 077
mkdir -p models results
../env/bin/python code/check.py
../env/bin/python code/test_bridge.py
../env/bin/python code/audit.py
../env/bin/python code/study.py train ordinary 1
../env/bin/python code/study.py train primary 1
../env/bin/python code/study.py test ordinary 1
../env/bin/python code/study.py test primary 1
```

The number selects one of five matched shuffles from `notes/plan.json`. For the original checkpoint, skip training and run `code/study.py test v2 1`. `probe` is a third operation for diagnostics on a completed cell. GPU kernels, OS versions and concurrent use can affect timing and numeric reproducibility. The hash checks validate input versions and the example stream, without assuming exact model weights on different hardware.

## What the controls do

The model is the existing six-block decoder with tied embeddings. Each 960-step training run uses 32 simulator rows, 8 open-ended tasks and 12 replays per update. The context is fully masked in the token loss. The predictor reads the hidden states at the B and colon in the final response marker after block four. Those states see the dialogue and cannot see the reply. In the selected version the target is the pooled response alone under an exponential moving average of the same model. The target branch cannot receive gradients. A contrastive loss makes the future prediction match its paired response within the batch. The target model and prediction head do not enter the main inference graph.

The other comparisons distinguish the example mixture from the learning objective. They include 1,024 ordinary updates for approximate compute parity, explicit action and topic labels using fixed class prototypes, cosine prediction of a clean state, cosine prediction of the future reply and a permuted-target negative control. The initial two-vector pilots were used for development. A separate follow-up tested that communication limit on the independent suites after the main comparison. The limit changes the inference graph. The optional eight-candidate experiment adds the prediction head back at inference and is reported separately.

## Limits

Template families and training shuffles give a useful uncertainty estimate for these tests. They do not sample the whole distribution of real conversations. The original model learned from private messages, a small English corpus, and pre-existing synthetic dialogues. The [SODA dataset](https://huggingface.co/datasets/allenai/soda) was distilled from a model. No new frontier-model teacher supplied training labels. The reviewed answers were graded by AI agents from the same model family. This does not measure the owner's personal preferences.

## Reproducing the supplementary checks

Run the commands in a fresh Mac lab. Copy the original input files and relative folder layout before starting. The actual primary training commands must be run for each listed name before the corresponding diagnostics. Run 1 is shown below. The ordinary and selected models are m1o and m1j. The permuted-target control is m1p. Its arm name is placebo. The main study requires all seven arms and five shuffles. The v2 model is scored once per sampling stream, then probed only once.

```sh
../env/bin/python code/study.py probe primary 1
../env/bin/python code/ladder.py m1o m1j
../env/bin/python code/intent_probe.py m1o m1j
../env/bin/python code/cue.py m1o m1j
../env/bin/python code/private_rank.py m1o m1j
../env/bin/python code/rerank.py 1
../env/bin/python code/forecast.py m1j m1p
../env/bin/python code/alternatives.py m1j
../env/bin/python code/lowercase.py m1o m1j
../env/bin/python code/fresh_infer.py m1o m1j
../env/bin/python code/twoacts.py m1o m1j
../env/bin/python code/verbs.py m1o m1j
```

Reranking covers shuffles 1 through 3. The other primary and ordinary diagnostics cover all five. The forecast check also covers the permuted-target control on all five shuffles. The original action check and direct cue intervention include v2, ordinary, selected JEPA, labels, state and future. The two-action and newly written transfer checks use v2, ordinary and selected JEPA.

Repeat the following with 1, 2 and 3. Every call to longstudy starts from the original v2 checkpoint or reuses the completed receipts for that specific experimental run. Each new trial trains for 2,880 updates. The dialogue trials replace 40 task rows with dialogue per update. The split study changes the architecture and tests three different sources of encoder gradients with a frozen token table.

```sh
../env/bin/python code/dialogue_study.py 1
../env/bin/python code/longstudy.py 1
../env/bin/python code/check_split.py
../env/bin/python code/split_study.py 1
../env/bin/python code/forecast.py split1j split1e
```

For the additional reader control, create the common starting model once in a fresh lab. Verify the gradients at that starting checkpoint. Then run the final command for 1, 2 and 3. The first call also scores the starting model on the independent suites. See `notes/WARM.md` for the interpretation limits.

```sh
../env/bin/python code/learn.py dbridge0 ntp --scale 0 --bridge
../env/bin/python code/respond.py dbridge0
../env/bin/python code/check_warm.py
../env/bin/python code/warm.py 1
```

The shell runner used for this work had a 290-second command limit. The second and third long studies ran with the full unmodified driver. The caller monitored their process IDs and verified their exit status and receipts after completion. For the split study one can also invoke `code/split_train_one.py 1` three times. This calls the same study code and returns after each completed arm. The full driver verifies all receipts.

All new chat prompts and individual rated replies in the report are fictional. Check `notes/MECHANISM.md`, `notes/SPLIT.md`, `notes/TWOACTS.md`, `notes/CASING.md`, `notes/TRANSFER.md` and `notes/PRIVATE_RANK.md` for the scope of each additional check. The word forecast uses saved moving-average targets. The personal ranker and reranker use the online model for encoding candidates. The grader panels are conditional on their original shuffles and ratings. Regrading is possible from the saved anonymous response files, but a new panel will generally differ. The scores alone cannot establish that the bot has the owner's personality.

## Follow-up conversations

The first long-budget result and the dialogue mix suggested a possible benefit for everyday chat on previously reviewed prompts. A fresh comparison was defined in `notes/REPLICATION.md`. It has 128 new prompts from four independent writers. The controls, prompt checks, three synchronized sampling streams and the grading criteria are fixed. One writer changed a near-duplicate premise before any model saw these prompts. Both versions of that check concerned only fictional prompts.

Once the three longer runs and three dialogue runs have trained and passed their own benchmark checks, use `../env/bin/python code/newchat.py --generate` in the Mac lab to create the 1,920 sampled replies. The generation stage verifies prompt lengths, input hashes and duplicate checks against the prior suites and adaptation corpora. It stores no real chat turns. On the research host, `python3 code/newchat_grade.py grade` verifies prompt IDs, decoding, duplicate handling, both anonymous ratings and run provenance against the saved outputs. It also computes fit intervals and both comparison thresholds. The existing grading files are sufficient. The preparation command with `mix` is only for a new ungraded study with no existing answer key.

The post hoc comparison in `notes/ALTERNATIVES.md` uses the five selected JEPA heads to score correct, competing and absent words for the same prompt. It reads the saved EMA teacher, so run it after the word forecast and before discarding any training-only weights.

The post hoc verb reversal check is in `notes/VERBS.md`. We independently verified that each paired prompt uses the exact same token counts and differs in just two token positions.

## Checksums

The finished archive on the research host has a top-level `evidence.sha256`. Verify it from the lab root with `sha256sum --quiet -c evidence.sha256` before rerunning analyses. Training receipts record weight digests. `results/inventory.json` describes the checkpoints before local disk cleanup. Only the first matched ordinary and JEPA models are needed for the interactive comparison. Rerunning diagnostics that use discarded checkpoints requires reproducing those training cells.
