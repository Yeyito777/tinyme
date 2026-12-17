# Discord client

The client uses PyTorch on CPU, a local checkpoint, the shared tokenizer and a local phrase filter. It keeps at most eight exchanges per branch, bounds the number of branches and conversations, and keeps history in memory. Replies to earlier bot messages can branch. Unknown references start with empty history. A direct mention or reply addresses the bot. `/ask` is independent and `/forget` clears the current channel.

## Offline test

From the repository root in a virtual environment, run the following. No account or server is needed. The test uses synthetic input, mocked Discord events and a temporary copy of the public chat model.

```sh
python -m pip install -r tiny-v2/stage/requirements.txt
python tools/fetch.py chat
python tools/check_bot.py
```

## Private installation

Use a separate private directory with the stage scripts and fetched tokenizer files. The original application used a private V2 checkpoint named `me.safetensors`. Only use data you have permission to process. Set `TINYME_MESSAGES` to a local JSONL path with one content field per message. Run `python privacy.py` in that directory to create the local index. Keep both files private. The filter reduces verbatim repetition and can miss personal details and paraphrases.

The client reads `TINYME_GUILD_ID`, `TINYME_BOT_ID` and `TINYME_DISCORD_BOT_TOKEN` from the process environment. Supply your own IDs and inject the token at runtime. The application uses the Message Content intent and registers two commands in that guild on startup. Running `python bot.py` will connect to Discord. The service example illustrates a user-level installation. Adjust paths to the private directory and protect the environment file.

The artwork and production configuration are omitted. The original avatar was a frame from [this video](https://www.youtube.com/watch?v=4aFC2oC-wHA).
