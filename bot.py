# /// script
# requires-python = ">=3.12"
# dependencies = [
#     "python-telegram-bot>=21.0",
#     "httpx>=0.27",
#     "python-dotenv>=1.0",
# ]
# ///

import logging
import os
import sqlite3

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger(__name__)

TOKEN = os.environ["TELEGRAM_TOKEN"]
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "llama3.2")
DB_PATH = os.getenv("DB_PATH", "messages.db")
SUMMARY_PROMPT = os.getenv(
    "SUMMARY_PROMPT",
    "Provide a concise executive summary of the following chat transcript, "
    "highlighting key decisions, action items, and topics discussed.",
)


# --- db ---


def _db() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            chat_id   INTEGER NOT NULL,
            msg_id    INTEGER NOT NULL,
            user      TEXT,
            text      TEXT,
            ts        TEXT NOT NULL,
            PRIMARY KEY (chat_id, msg_id)
        )
    """)
    con.commit()
    return con


DB = _db()


def save(chat_id: int, msg_id: int, user: str, text: str, ts: str) -> None:
    DB.execute(
        "INSERT OR IGNORE INTO messages VALUES (?,?,?,?,?)",
        (chat_id, msg_id, user, text, ts),
    )
    DB.commit()


def fetch_from(chat_id: int, ts: str) -> list[tuple[str, str, str]]:
    cur = DB.execute(
        "SELECT user, text, ts FROM messages WHERE chat_id=? AND ts >= ? ORDER BY ts",
        (chat_id, ts),
    )
    return cur.fetchall()


# --- llm ---


async def llm_summarize(transcript: str) -> str:
    payload = {
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": f"{SUMMARY_PROMPT}\n\n{transcript}"}],
        "stream": False,
    }
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(f"{LLM_BASE_URL}/v1/chat/completions", json=payload)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()


# --- handlers ---


async def on_message(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    if not msg or not msg.text:
        return
    user = (
        (msg.from_user.username or msg.from_user.first_name)
        if msg.from_user
        else "unknown"
    )
    save(msg.chat_id, msg.message_id, user, msg.text, msg.date.isoformat())


async def cmd_start(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    await update.effective_message.reply_text(
        "sumbot ready. Reply to any message with /summarize to summarize from that point."
    )


async def cmd_summarize(update: Update, _: ContextTypes.DEFAULT_TYPE) -> None:
    msg = update.effective_message
    reply = msg.reply_to_message

    if not reply:
        await msg.reply_text("Reply to a message to summarize from that point onwards.")
        return

    # ensure the anchor message is stored even if bot missed it
    anchor_user = (
        (reply.from_user.username or reply.from_user.first_name)
        if reply.from_user
        else "unknown"
    )
    if reply.text:
        save(
            reply.chat_id,
            reply.message_id,
            anchor_user,
            reply.text,
            reply.date.isoformat(),
        )

    rows = fetch_from(msg.chat_id, reply.date.isoformat())
    if not rows:
        await msg.reply_text("No messages found from that point.")
        return

    transcript = "\n".join(f"[{ts}] {user}: {text}" for user, text, ts in rows)
    log.info("Summarizing %d messages for chat %d", len(rows), msg.chat_id)

    status = await msg.reply_text(f"Summarizing {len(rows)} messages...")
    try:
        summary = await llm_summarize(transcript)
        await status.edit_text(f"*Summary*\n\n{summary}", parse_mode="Markdown")
    except Exception as exc:
        log.exception("LLM error")
        await status.edit_text(f"Failed to summarize: {exc}")


# --- main ---


def main() -> None:
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("summarize", cmd_summarize))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_message))
    log.info("Bot started (model=%s, llm=%s)", LLM_MODEL, LLM_BASE_URL)
    app.run_polling()


if __name__ == "__main__":
    main()
