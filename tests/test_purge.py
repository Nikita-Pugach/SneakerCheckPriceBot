"""Purging tracked messages must be able to spare one on screen."""

import asyncio

from sneaker_bot.services.messages import purge


class FakeBot:
    def __init__(self):
        self.deleted = []

    async def delete_message(self, chat_id, message_id):
        self.deleted.append((chat_id, message_id))


class FakeState:
    def __init__(self, data):
        self.data = dict(data)

    async def get_data(self):
        return dict(self.data)

    async def update_data(self, **kwargs):
        self.data.update(kwargs)


def _state():
    return FakeState(
        {
            "sent": [
                {"chat_id": 1, "message_id": 10},
                {"chat_id": 1, "message_id": 11},
            ],
            "prompt_refs": [{"chat_id": 1, "message_id": 12}],
        }
    )


def test_purge_deletes_everything_by_default():
    async def scenario():
        state = _state()
        bot = FakeBot()
        deleted = await purge(state, bot)
        return deleted, bot

    deleted, bot = asyncio.run(scenario())
    assert deleted == 3
    assert (1, 12) in bot.deleted


def test_purge_keeps_the_message_the_user_tapped():
    async def scenario():
        state = _state()
        bot = FakeBot()
        deleted = await purge(state, bot, keep=(1, 10))
        return deleted, bot

    deleted, bot = asyncio.run(scenario())
    assert deleted == 2
    assert (1, 10) not in bot.deleted
    assert (1, 11) in bot.deleted
