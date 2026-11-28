"""Replacing a prompt must not leave the chat empty for a moment."""

import asyncio

from sneaker_bot.services import utils


class FakeBot:
    def __init__(self):
        self.deleted = []

    async def delete_message(self, chat_id, message_id):
        self.deleted.append((chat_id, message_id))


class FakeState:
    def __init__(self, data=None):
        self.data = dict(data or {})

    async def get_data(self):
        return dict(self.data)

    async def update_data(self, **kwargs):
        self.data.update(kwargs)


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id


class FakeSent:
    def __init__(self, chat_id, message_id):
        self.chat = FakeChat(chat_id)
        self.message_id = message_id


class FakeMessage:
    def __init__(self, chat_id=1):
        self.chat = FakeChat(chat_id)
        self.sent = []
        self.bot = FakeBot()

    async def answer(self, text, **kwargs):
        self.sent.append(text)
        return FakeSent(self.chat.id, len(self.sent))


def test_previous_prompt_is_deleted_only_after_the_new_one_is_sent():
    async def scenario():
        state = FakeState({"prompt_refs": [{"chat_id": 1, "message_id": 42}]})
        message = FakeMessage()
        await utils.replace_prompt(message, state, text="next step")
        return message, state

    message, state = asyncio.run(scenario())

    assert message.sent == ["next step"]
    assert message.bot.deleted == [(1, 42)]
    assert state.data["prompt_refs"] == [{"chat_id": 1, "message_id": 1}]


def test_no_previous_prompt_means_nothing_to_delete():
    async def scenario():
        state = FakeState()
        message = FakeMessage()
        await utils.replace_prompt(message, state, text="first step")
        return message

    message = asyncio.run(scenario())

    assert message.sent == ["first step"]
    assert message.bot.deleted == []
