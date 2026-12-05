from aiogram import Router

from .back_head_menu_button import router as back_head_menu_router
from .check_button import router as check_router
from .filters import router as filters_router
from .help_command import router as help_router
from .history_button import router as history_router
from .know_button import router as know_router
from .news_button import router as news_router
from .other_text import router as other_router
from .size_button import router as size_router
from .start_command import router as start_router
from .stats_command import router as stats_router
from .subscriptions_button import router as subscriptions_router
from .text_query import router as text_query_router

router = Router()

router.include_router(start_router)
router.include_router(back_head_menu_router)
router.include_router(check_router)
router.include_router(news_router)
router.include_router(know_router)
router.include_router(filters_router)
router.include_router(history_router)
router.include_router(help_router)
router.include_router(stats_router)
router.include_router(subscriptions_router)
router.include_router(size_router)
router.include_router(text_query_router)
router.include_router(other_router)
