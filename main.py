import asyncio
import logging
import os
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramAPIError
from aiogram.types import Message

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing.")

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO").upper(),
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("sticker-gif-cleaner")

bot = Bot(token=TOKEN)
dp = Dispatcher()


def should_delete(message: Message) -> bool:
    """Return True for Telegram stickers and GIF-style animations."""
    return bool(message.sticker or message.animation)


async def remove_if_needed(message: Message) -> None:
    # This bot is intended for channel posts only.
    if message.chat.type != ChatType.CHANNEL:
        return

    if not should_delete(message):
        return

    try:
        await message.delete()
        logger.info(
            "Deleted %s from channel %s (%s), message_id=%s",
            "sticker" if message.sticker else "GIF/animation",
            message.chat.title or "untitled",
            message.chat.id,
            message.message_id,
        )
    except TelegramAPIError:
        logger.exception(
            "Could not delete message_id=%s in channel_id=%s. "
            "Check that the bot is an administrator with Delete Messages permission.",
            message.message_id,
            message.chat.id,
        )


@dp.channel_post()
async def handle_channel_post(message: Message) -> None:
    await remove_if_needed(message)


@dp.edited_channel_post()
async def handle_edited_channel_post(message: Message) -> None:
    # Also remove a channel post if it is edited into a sticker or GIF.
    await remove_if_needed(message)


async def main() -> None:
    logger.info("Sticker + GIF cleaner is starting.")
    logger.info("Listening for channel posts in every channel where this bot is an admin.")
    try:
        await dp.start_polling(
            bot,
            allowed_updates=["channel_post", "edited_channel_post"],
        )
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
