"""Bot de Telegram: recibe mensajes y los reenvía a la API del coach.

Ejecutar en local:
    python -m app.telegram_bot
"""
import logging

import httpx
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

from app.config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("coach-bot")
# httpx registra cada URL de Telegram, y esas URL incluyen el token: se silencia
logging.getLogger("httpx").setLevel(logging.WARNING)

DISCLAIMER = (
    "Aviso: soy un asistente informativo. No reemplazo a un entrenador ni a un profesional "
    "de la salud."
)

HELP = (
    "Hola, soy tu coach virtual de running.\n\n"
    "1) Registra tu perfil:\n"
    "   /perfil <nivel> <días por semana> <objetivo>\n"
    "   Ejemplo: /perfil principiante 3 correr mis primeros 5K\n"
    "   Niveles: principiante, intermedio, avanzado\n\n"
    "2) Pregúntame lo que quieras, por ejemplo:\n"
    "   ¿Cómo debo calentar antes de correr?\n\n"
    f"{DISCLAIMER}"
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP)


async def perfil(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    args = context.args or []
    if len(args) < 3 or not args[1].isdigit():
        await update.message.reply_text(
            "Formato: /perfil <nivel> <días por semana> <objetivo>\n"
            "Ejemplo: /perfil principiante 3 correr mis primeros 5K"
        )
        return
    level, days, goal = args[0], int(args[1]), " ".join(args[2:])
    user_id = str(update.effective_user.id)
    async with httpx.AsyncClient(timeout=30) as client:
        r = await client.put(
            f"{settings.api_url}/profile/{user_id}",
            json={"level": level, "goal": goal, "days_per_week": days},
        )
    if r.status_code == 200:
        await update.message.reply_text(
            f"Perfil guardado: {level}, {days} días por semana, objetivo: {goal}"
        )
    else:
        detail = r.json().get("detail", "Error al guardar el perfil")
        await update.message.reply_text(f"No pude guardar tu perfil: {detail}")


async def answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = str(update.effective_user.id)
    await update.message.chat.send_action("typing")
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            r = await client.post(
                f"{settings.api_url}/ask",
                json={"user_id": user_id, "question": update.message.text},
            )
            r.raise_for_status()
        await update.message.reply_text(r.json()["answer"])
    except httpx.HTTPError:
        log.exception("Error llamando a la API")
        await update.message.reply_text("Tuve un problema al procesar tu pregunta. Intenta de nuevo.")


def main() -> None:
    if not settings.telegram_token:
        raise SystemExit("Falta TELEGRAM_BOT_TOKEN en el archivo .env")
    app = Application.builder().token(settings.telegram_token).build()
    app.add_handler(CommandHandler(["start", "ayuda"], start))
    app.add_handler(CommandHandler("perfil", perfil))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer))
    log.info("Bot iniciado")
    app.run_polling()


if __name__ == "__main__":
    main()
