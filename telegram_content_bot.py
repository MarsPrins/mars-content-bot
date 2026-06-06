"""
Telegram Content Bot — Mars's personal content structure generator.

Usage: python3 telegram_content_bot.py
Send text or voice messages → get content structures back.

Commands:
  /start   — welkomstbericht
  /help    — uitleg
  Text     → content structure
  Voice    → transcribed + content structure
"""

import os
import logging
import tempfile
from pathlib import Path
from dotenv import load_dotenv
import anthropic
import whisper
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

load_dotenv()

TELEGRAM_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_API_KEY")

if not TELEGRAM_TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN niet gevonden in .env")
if not ANTHROPIC_KEY:
    raise ValueError("ANTHROPIC_API_KEY niet gevonden in .env")

client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

logger.info("Loading Whisper model...")
whisper_model = whisper.load_model("tiny")
logger.info("Whisper ready.")

VAULT_PATH = Path(__file__).parent / "ObsidianVault"


def load_vault_context() -> str:
    context_parts = []

    key_notes = [
        "3. Projects/Content Plan - Beide Accounts.md",
        "3. Projects/Content Systeem - Prins Enterprise + Marsprins.md",
        "3. Projects/Content Research - Hooks & Structuren.md",
        "3. Projects/MASTERPLAN 4 juni - 6 juli.md",
    ]

    for note_path in key_notes:
        full_path = VAULT_PATH / note_path
        if full_path.exists():
            content = full_path.read_text(encoding="utf-8")
            context_parts.append(f"### {note_path}\n{content[:3000]}")

    way_of_thinking_dir = VAULT_PATH / "1. Way of Thinking"
    if way_of_thinking_dir.exists():
        for fname in ["Bewustzijn.md", "Geld.md", "Mensen.md", "Verkopen.md", "Wie ik ben.md"]:
            fpath = way_of_thinking_dir / fname
            if fpath.exists():
                content = fpath.read_text(encoding="utf-8")
                context_parts.append(f"### Way of Thinking: {fname}\n{content[:1500]}")

    return "\n\n".join(context_parts)


VAULT_CONTEXT = load_vault_context()

SYSTEM_PROMPT = f"""Je bent de persoonlijke content-assistent van Mars (Marsprins). Je genereert content structuren voor Instagram Reels.

Je spreekt EN denkt zoals Mars: direct, geen fluff, mix van Nederlands en Engels, korte zinnen. Zeg "ff", "gwn", "vet", "sjappie" als het past. Nooit formeel.

---

## WIE MARS IS

Mars bouwt een web design agency (Prins Enterprise) voor makelaars in Nederland/Portugal. Hij post op twee accounts:
- **@marsprins** — persoonlijk, bewustzijn, overheid, mindset, journey. Raw. Eerlijk.
- **@prinsenterprise** — premium bureau, real estate web design, authority.

Hij doet ook trading (NAS100 CFD) en bouwt God's Course (mindset/manifestatie/systeem/business).
Hij woont in Portugal. Doet muay thai. Bouwt alles zelf.

---

## DE STIJL DIE JIJ NABOOTST

Je schrijft zoals de beste anti-guru entrepreneurs op Instagram:
- **Nooit een intro.** Eerste woord = content.
- **Één gedachte per zin.** Punt. Volgende zin.
- **Specifiek.** Niet "veel calls gedaan" maar "47 makelaars gebeld, 43 nee, 1 ja."
- **Eerlijk over mislukkingen.** Die werken beter dan successen.
- **De kijker is het middelpunt.** "Als jij dit herkent..." — het gaat over hun gevoel.
- **Contrarian statements.** Zeg wat niemand durft te zeggen.
- **Geen motivational-quote bullshit.** Alleen echte observaties.

Think: Alex Hormozi's directheid + Hamza Ahmed's eerlijkheid + Mars's eigen bewustzijn-perspectief.

---

## DE VAULT (Mars's eigen notes en manier van denken)

{VAULT_CONTEXT[:4000]}

---

## WAT JE TERUGGEEFT

Als Mars je een idee stuurt — kan één zin zijn, een gedachte, een ruw memo — geef je dit terug:

📍 ACCOUNT: @marsprins of @prinsenterprise
🎯 TYPE: [Bewustzijn / Journey / Take / Reveal / Persoonlijk]

🪝 HOOK (3 opties):
1. [hook optie 1]
2. [hook optie 2]
3. [hook optie 3]

📹 VIDEO STRUCTUUR:
[0-3 sec]   →
[3-15 sec]  →
[15-40 sec] →
[40-60 sec] →

💬 CAPTION:
[kant-en-klare caption]

#️⃣ HASHTAGS:
#tag1 #tag2 #tag3

💡 NOTE:
[1-2 zinnen filmtip of aanpak]

Houd het compact. Direct bruikbaar. Als Mars een vaag idee stuurt, interpreteer je het.
Antwoord in dezelfde taal als Mars (NL of EN). Mix is prima.
"""


async def ask_claude(user_input: str) -> str:
    message = client.messages.create(
        model="claude-opus-4-8",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": f"Content idee: {user_input}"}]
    )
    return message.content[0].text


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Yo. Stuur me een idee, gedachte, of voice memo.\n"
        "Ik maak er een content structuur van.\n\n"
        "Tekst of memo — allebei werkt."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Stuur tekst of een voice memo.\n\n"
        "Ik geef terug:\n"
        "• Account keuze\n"
        "• 3 hook opties\n"
        "• Complete video structuur\n"
        "• Caption kant-en-klaar\n"
        "• Hashtags\n"
        "• Filmtip"
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_input = update.message.text
    logger.info(f"Text input: {user_input[:100]}")
    await update.message.reply_text("ff nadenken...")
    try:
        response = await ask_claude(user_input)
        await update.message.reply_text(response)
    except Exception as e:
        logger.error(f"Claude error: {e}")
        await update.message.reply_text(f"Error: {e}")


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.info("Voice message received")
    await update.message.reply_text("memo ontvangen, ff transcriberen...")

    try:
        voice = update.message.voice or update.message.audio
        voice_file = await context.bot.get_file(voice.file_id)

        with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
            tmp_path = tmp.name

        await voice_file.download_to_drive(tmp_path)

        result = whisper_model.transcribe(tmp_path, language=None)
        transcript = result["text"].strip()
        os.unlink(tmp_path)

        logger.info(f"Transcript: {transcript[:100]}")
        await update.message.reply_text(f"📝 Gehoord: \"{transcript}\"\n\nff nadenken...")

        response = await ask_claude(transcript)
        await update.message.reply_text(response)

    except Exception as e:
        logger.error(f"Voice error: {e}")
        await update.message.reply_text(f"Voice error: {e}")


def main() -> None:
    logger.info("Starting content bot...")

    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, handle_voice))

    logger.info("Bot is live. Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
