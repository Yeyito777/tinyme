# V1 client history

The first client shared history across an entire channel. Its phrase filter also used fewer checks. This copy keeps the original handlers, sampler and tests, with deployment disabled. The [V2 client](../../tiny-v2/stage/README.md) superseded it.

The network is identical to [the V1 network](../code/network.py). For a private offline reconstruction, copy that module and the two fetched tokenizer files into this directory, then add your own V1 checkpoint and index. The old evaluation scripts use this layout. For a public smoke test with non-personal data, use `python tools/check_bot.py --legacy` from the repository root after installing the V2 client requirements and fetching the public chat model.
