import os

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from dotenv import load_dotenv

load_dotenv()
_token = os.getenv("SECRET_TOKEN_BOT")
if not _token:
    raise RuntimeError(
        "SECRET_TOKEN_BOT is not set: copy .env.template to .env and paste the token"
    )
BOT_TOKEN = _token


bot = Bot(
    token=BOT_TOKEN,
    default=DefaultBotProperties(parse_mode="HTML")
)

dp = Dispatcher()