# Reply evaluation

The independent suites were written by separate agents who had no training data. All grading prompts will contain synthetic contexts and privacy-filtered generated replies only. No author logs or private messages. No runtime teacher. These are AI judgements, not the user's own preference ratings.

For each of the 112 action contexts and 72 casual prompts, show the original scenario and rubric. Render replies from the frozen baseline, ordinary matched training, primary JEPA and label baseline, sampled at temperature 0.67 with 40 candidates and the predeclared first seed. Include the second matched ordinary and JEPA seed as a sensitivity check. Randomize display order per prompt and judge and deduplicate identical replies within that prompt. Use opaque codes. Have two independent reviewers rate each response:
- Fit 0 for irrelevant, opposite, empty, or failure to act. 1 for partial or ambiguous fit. 2 for the intended action or an appropriate conversational move. The individual scenario's rubric takes priority.
- Naturalness 0 for broken, disconnected or conspicuously implausible. 1 for intelligible but stiff, canned or oddly phrased. 2 for a plausible informal message. This does not verify imitation of a particular individual.
- Compare mean ratings, rate at 2 and paired cases where both opposing intentions are fulfilled, averaged over judges. Compare JEPA to ordinary within prompt, judge and seed. Report ties and judge agreement. Report conditional wins separately from net wins. The same 184 prompts across two seeds are repeated observations.

Calibrate with the actual examples and the reconstructed haiku cue. A valid three-line structure is distinct from meter and topic. Record whether the model is recalling training text exactly. For private style and relevance, only aggregate metrics are saved on the Mac. No grading agent sees real messages.
