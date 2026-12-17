# tinyme v3 experiment

**Keep v2 live. Leave JEPA out of v3 on the evidence here.** I compared ways to continue training the same private 9,999,168-parameter model. The main study kept the runtime network identical in every arm. The split-encoder follow-up changed how history reaches the speaker.

## Explore the public study

Open [the offline report](report/public.html) in a browser. The two word suites show the synthetic prompts and which candidate words appeared in each generated reply. Free-form generations, private inputs and checkpoints stay local.

Use `python tools/check_results.py` from the repository root to recompute the overall result. The flags in [word-flags.json](results/word-flags.json) follow the order of the [sealed tests](sealed/). Each digit encodes one answer. Zero means neither candidate occurred, one means only the required word, two means only the competing word, and three means both. A pair passes when both digits are one. The public records support verification from these marks onward. Rescoring the original text requires the private archive.

## What the numbers mean

| Test | Live v2 | Ordinary | JEPA |
|---|---:|---:|---:|
| Both variants right, greedy | 1.39% | 3.05% | 4.26% |
| Both variants right, sampled | 1.87% | 3.57% | 3.83% |
| Fully appropriate rating on everyday chat | 16.0% | 14.6% | 10.4% |

The first two rows cover 376 pairs. The correct word changes between two similar conversations. A pair only passes when both answers include the required word and omit the other. The two independently written suites have equal weight. The third row uses blind AI ratings on 72 fictional conversations. It covers two matched shuffles for ordinary training and JEPA and one sample stream for v2.

The primary gain was 1.21 percentage points, with a 95% bootstrap interval from −0.47 to +3.25. It fell short of the five-point decision threshold. After inspecting the results, I found that two prompt families accounted for 94.8% of the weighted net gain. A few improvements were real on those examples. Generalization was weak.

The clearest clue came from comparing words for exactly the same chat. The internal forecast ranked the right word above an unmentioned word 77.0% of the time. It also ranked the wrong word from the chat above an unmentioned word 76.9% of the time. When both candidates were in the chat, the right one beat the wrong one just 50.8% of the time. This diagnostic suggests that recognizing the subject came more easily than working out which choice the user meant. The forecast head is only used for training and analysis.

Given two candidate words and two conversations, the learned predictor chose the correct pairing on 80.9% of development pairs from familiar task types and 50.6% of independently written pairs. A guess averages 50%. This measures the alignment of internal predictions. Generating the right words with no answer options is a separate, harder test.

For example, read “please do the first one and skip the second one” and then swap the two verbs. A separate classifier reading tinyme’s internal state picked the same action 92.8% of the time after the swap. The model produced identical text 56.3% of the time. The classifier was a diagnostic and played no part in producing the reply.

In a follow-up, two blind AI panels scored 1,920 replies to 128 new fictional conversations. On a 0–2 scale for how well the answer fit, JEPA gained 0.018 over ordinary training with added dialogue and 0.026 with three times as many updates. Both intervals include zero. Live v2 averaged 0.612, the dialogue JEPA model 0.603 and the longer JEPA model 0.555. These are AI ratings of conversational fit. Your personal preference could differ.

There was a narrower positive result. Two independent authors wrote 128 new pairs about list position and changes over time. I chose these skills after seeing where the method did best. JEPA got both replies right on 14.84% versus 10.47% for ordinary training. This suggests a benefit for those specific requests. The fresh chat ratings above leave little reason to expect a similar benefit in general conversation.

A final test forced the speaker to get the whole conversation through two vectors. Starting directly from v2 failed for both ordinary training and JEPA. With a four-block reader that already knew how to use those two vectors, I then compared two versions of the reader. Learning solely from predicted reply vectors during this phase raised familiar success to 30.6% versus 26.1% for ordinary word feedback. On the independent tests the scores were 1.47% and 1.70%. The weights in the original reader had learned from words before these trials.

The scores concern this continuation of v2. They do not establish what would happen in larger models, with more varied data, or with a different training objective from random initialization. None of the trials was deployed.

## Trial count and verification

The study completed 29 pilot runs, 35 main runs and 27 follow-ups on the Mac. Each of the 91 resulting models had 9,999,168 inference weights. Training loops took 91.6 minutes combined, excluding inference, analysis, grading and one interrupted partial run. The evaluation checks covered 82,880 main outputs, 43,512 initial follow-up outputs and 14,504 outputs in the final comparison. These counts include repeated prompts and multiple draws. The interactive report was checked against all 37,760 replies available in its browser.

## Files

- [Study design](PROTOCOL.md) and [freeze](notes/FREEZE.md) give the original decision rule. Follow-up checks are documented individually under [notes](notes/).
- [Run parameters](results/runs.json), [main summary](results/summary.json), [chat replication](results/replication.json) and [word comparisons](results/alternatives.json) are machine-readable. Hashes and counts in the original [inventory summary](results/archive.json) describe the private run archive. The interactive public report replaces the original reply log with candidate matches.
- The [original lab procedure](REPRODUCE.md) documents the private environment. Training data under corpus/ contains the synthetic tasks only. No personal replay cache or SODA dialogue array is included. The public cross-checks in the root README can run independently.
