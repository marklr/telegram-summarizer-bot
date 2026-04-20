# sumbot

Telegram bot that summarizes chat history using any OpenAI-compatible LLM (Ollama, OpenAI, Groq, etc.).

Reply to any message with `/summarize` and the bot summarizes everything from that message onwards.

## Requirements

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A Telegram bot token (get one from [@BotFather](https://t.me/BotFather))
- An LLM backend (Ollama by default)

## Setup

**1. Clone and enter the repo**

```sh
git clone [<repo-url>](https://github.com/marklr/telegram-summarizer-bot)
cd sumbot
```

**2. Copy the env file and fill it in**

```sh
cp .env.example .env
```

Open `.env` and set `TELEGRAM_TOKEN` to your bot token. The rest of the defaults work if you have Ollama running locally.

**3. (Ollama only) Pull the model**

```sh
ollama pull llama3.2
```

## Run

```sh
uv run bot.py
```

`uv` handles the virtualenv and dependencies automatically — no `pip install` needed.

## LLM backends

Switch backends by editing `.env`:

```sh
# Ollama (default)
LLM_BASE_URL=http://localhost:11434
LLM_MODEL=llama3.2

# OpenAI
LLM_BASE_URL=https://api.openai.com
LLM_MODEL=gpt-4o-mini

# Groq
LLM_BASE_URL=https://api.groq.com/openai
LLM_MODEL=llama-3.3-70b-versatile
```

For OpenAI/Groq you'll also need to set the appropriate `OPENAI_API_KEY` / `GROQ_API_KEY` env var (check the provider's docs).

## Usage

1. Add the bot to a Telegram group
2. Chat normally — the bot silently records messages
3. Reply to any message with `/summarize` to get a summary from that point forward

## Config reference

| Variable | Default | Description |
|---|---|---|
| `TELEGRAM_TOKEN` | *(required)* | Bot token from BotFather |
| `LLM_BASE_URL` | `http://localhost:11434` | Base URL of any OpenAI-compatible API |
| `LLM_MODEL` | `llama3.2` | Model name to use |
| `DB_PATH` | `messages.db` | SQLite database file path |
| `SUMMARY_PROMPT` | *(see .env.example)* | System prompt for the summary |
