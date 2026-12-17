# Method references

- [I-JEPA by Assran et al.](https://arxiv.org/abs/2301.08243) predicts hidden representations of held-out image blocks. The context and target idea inspired these text experiments. Predicting full replies is a different task.
- [LLM-JEPA](https://arxiv.org/abs/2509.14252) adds an embedding objective to language-model training, aligning independent views with a tied predictor. The pilot's last-token cosine variants are adaptations to a turn boundary. They do not reproduce that paper's datasets, pretrained models or schedule.
- [Representation Without Reward](https://arxiv.org/abs/2605.15394) reports a separate audit on text-to-regex with LoRA. It motivates separating the score on hidden representations from the score on decoded answers. It does not establish the outcome for tinyme.
- [The JEPA Paradox in Language](https://arxiv.org/abs/2607.23531) discusses the difficulty of representing several valid text completions with one regression target. Its squared-error and collapse analysis does not explain every contrastive or generative setup. See the actual predictor and probe checks for this model.
- [CMU Pronouncing Dictionary](https://github.com/cmusphinx/cmudict) supplies pronunciation variants for the syllable count. Three lines or a passing meter flag alone do not certify a good haiku.
