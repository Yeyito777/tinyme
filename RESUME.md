# Returning to tinyme

The stable baseline at the pause was V2. The V3 branch was an experiment. Nothing from it replaced the bot.

1. Start with the [V3 summary](tiny-v3/README.md) and the [two independent word suites](tiny-v3/sealed/). Check the published scores with `python tools/check_results.py`.
2. For the original owner's setup, `tiny-me` runs V2 on the Mac. The private comparison launcher is `~/.local/share/tiny/v3lab/compare.command`. Use `/reveal` to identify the models. The launcher compares V2 with the first matched ordinary and JEPA continuations. The public CPU demo uses the earlier dialogue model.
3. Preserve the original evidence. Use a new working directory for any additional experiments. Keep private data outside this checkout. The [original lab procedure](tiny-v3/REPRODUCE.md) assumes the owner's MLX layout and training inputs.
4. If the GitHub repository is read-only, unarchive it before pushing. The release tag `shelf-2026-12-17` identifies the published model bundle. The main branch also contains the earlier V1 intervention scripts and the offline V1 client.

The most useful next question is whether the model can distinguish *which* action was requested when both are named. In the existing study the forecast often recognized words that had appeared, yet chose the correct one over a competing word only 50.8% of the time. Future work could hold the words fixed and change only the relation or instruction. Use fresh prompts for a new decision because the archived evaluations have been inspected.
