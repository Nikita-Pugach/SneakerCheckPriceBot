from aiogram.fsm.context import FSMContext


async def delete_last_prompt_on_reply(state: FSMContext, bot, chat_id: int) -> bool:
    """Delete the last prompt the bot sent before the user answered it.

    Uses state['prompt_refs']; returns False when there is nothing to delete.
    """
    data = await state.get_data()
    prompts = data.get("prompt_refs", [])
    if not prompts:
        return False

    last = prompts.pop()
    await state.update_data(prompt_refs=prompts)

    try:
        await bot.delete_message(chat_id=last["chat_id"], message_id=last["message_id"])
        return True
    except Exception:
        return False


async def replace_prompt(ctx, state: FSMContext, text: str, **kwargs):
    """Send the next step, then remove the previous one.

    Deleting first left the chat empty for a moment: on a brand-new chat
    Telegram painted its "start the bot" placeholder over the gap.
    """
    from sneaker_bot.services.send_messages import send_prompt

    data = await state.get_data()
    prompts = list(data.get("prompt_refs", []))
    previous = prompts[-1] if prompts else None

    sent = await send_prompt(ctx, state, text=text, **kwargs)

    if previous:
        try:
            await ctx.bot.delete_message(
                chat_id=previous["chat_id"], message_id=previous["message_id"]
            )
        except Exception:
            pass
        data = await state.get_data()
        await state.update_data(
            prompt_refs=[
                ref for ref in data.get("prompt_refs", []) if ref != previous
            ]
        )

    return sent
