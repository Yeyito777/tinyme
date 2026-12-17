# Tiny v3 pilot • design before opening independent tests

Question: starting with the same privately trained tiny-me v2, is a joint-embedding objective worth keeping when the goal is to respond to a conversation in a characteristic style under a 10M deployed parameter limit? This is a continuation experiment, not a general claim about training from scratch or about human learning.

## Interventions

All candidates use the existing 9,999,168-weight v2. For each seed, shuffle the same examples identically, update all backbone weights with AdamW, and train the identical final-reply next-token loss. Mask the entire preceding conversation, including filler acknowledgments. Include the same replay of v2 data to protect existing skills. No external teacher, response lookup, generated chain of thought or runtime oracle. The only experimental change is extra supervision on the two existing positions B and : immediately before the answer. A causal transformer cannot see future text at these positions. Their states can affect subsequent computation but the decoder can also ignore them.

- Frozen v2 for scale.
- Ordinary final-reply training. This isolates the effect of the examples.
- Categorical supervision on the intended action and relevant content, with the same privileged simulator information as the state JEPA.
- JEPA-style state prediction. Encode a short clean description of the pending action and focus using the same transformer as the messy chat. Align two pre-answer hidden vectors with pooled target spans, stopping target gradients. A clean focus can be the answer value when a request is resolved by retrieval, e.g. the current name. Clean descriptions are never put in the dialogue. Test whether centering/normalizing the targets or adding contrastive separation improves plain alignment. A separate reply-target variant probes how predictable the wording is.
- Compare at fixed training tokens and check an ordinary baseline given extra updates to approximate the latent method's compute. Record timings. These are approximations, not identical FLOPs.

Use small pilot runs on developer examples only to check stability, tune auxiliary weight and choose the primary JEPA variant. Freeze main design and record hashes before inspecting independent tests. Use at least 3 paired shuffles for the main comparison, ideally 5. No intervention-specific sampling or prompts.

## Acceptance bar

Primary: on the independent pending-request and switch tests, report both-sides-correct rates within pairs (answer changes as it should) and per-question hit rates. Weight each suite equally. Count an accepted whole word only when no forbidden word appears. Use greedy decoding for the primary endpoint, plus sampling near deployed settings as a check. Cluster uncertainty over template families and paired training seeds, not each near-duplicate prompt. Also check old v2 tests, out-of-template social/creative requests and realistic chat, and the 496 private reply comparisons including average token loss. No private examples in the report. Examine the actual haiku exchange separately. An attempt, three lines and a valid 5-7-5 are distinct outcomes.

For 'much better', look for at least a 5 percentage point absolute lift in primary paired success over plain, a paired uncertainty interval excluding zero and corroborating improvements on unfamiliar intent follow-through. No compelling reason to adopt JEPA if the simpler direct supervision or comparable-compute baseline does as well. Check for meaningful regressions in open social replies, held-out DM fit, voice and old controls. This is a practical project decision, not a formal hypothesis test. If results are mixed or indistinguishable, leave JEPA out of production. Do not deploy from this experiment.

## Diagnostics

Measure how much information the latent contains, whether it varies across situations, whether it tracks the intended action and whether swapping pre-answer activations changes actual answer preferences. Distinguish collapse, a useful but unused representation, an overly easy target, and a lack of evidence at this training budget. Any follow-up chosen after reading independent test results must be labeled exploratory and verified on a fresh set if used to reverse a decision.
