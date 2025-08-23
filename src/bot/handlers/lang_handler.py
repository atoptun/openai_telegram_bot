import json
from json import JSONDecodeError

from openai import OpenAIError
from telegram import Update, ReplyKeyboardRemove, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

from bot.keyboards import get_menu_buttons
from bot.message_sender import send_html_message
from bot.resource_loader import load_prompt, load_menu
from db.enums import SessionMode
from services import OpenAIClient
from settings import get_logger, config


logger = get_logger(__name__)


async def handle_lang_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the language selection.

    Args:
        update (telegram.Update): The update triggered by a callback query.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): The context object containing bot data and user session state.

    Raises:
        RuntimeError: If OpenAI fails to respond or returns invalid JSON after retries.
    """
    mode = context.user_data.get("mode")
    if mode != SessionMode.LANG.value:
        return

    query = update.callback_query
    lang = query.data.removeprefix("lang_")

    openai_client: OpenAIClient = context.bot_data["openai_client"]

    user_message = f"Thanks for picking the language."
    prompt = f"Translate message to {lang}."
    try:
        reply, resp_id = await openai_client.ask_response(
            user_message=user_message,
            instructions=prompt,
        )
    except OpenAIError as e:
        logger.warning(f"Assistant failed in TALK mode: {e}")
        await update.message.reply_text("Assistant failed to respond. Please try again later.")
        return

    context.user_data[f"user_lang"] = lang
    # await send_html_message(update, context, reply)
    buttons = await load_menu("lang_final")
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=reply,
        reply_markup=get_menu_buttons(buttons)
    )
    await query.answer()


async def handle_lang_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the user language message.

    Args:
        update (telegram.Update): The update triggered by a callback query.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): The context object containing bot data and user session state.

    Raises:
        RuntimeError: If OpenAI fails to respond or returns invalid JSON after retries.
    """
    mode = context.user_data.get("mode")
    if mode != SessionMode.LANG.value:
        return

    openai_client: OpenAIClient = context.bot_data["openai_client"]

    user_message = update.message.text
    prompt = await load_prompt(f"lang")
    try:
        reply, resp_id = await openai_client.ask_response(
            user_message=user_message,
            instructions=prompt,
        )
        obj = dict(json.loads(reply))
        if not (isinstance(obj, dict) and {"lang_en", "lang_name"}.issubset(obj.keys())):
            raise JSONDecodeError("Invalid JSON format", reply, 0)

        user_message = f"Thanks for picking the language."
        prompt = f"Translate message to {obj['lang_en']}."
        reply, resp_id = await openai_client.ask_response(
            user_message=user_message,
            instructions=prompt,
        )

    except JSONDecodeError as e:
        logger.warning(f"JSON decode error: {e}")
        await update.message.reply_text("I can't determine the language. Please try again.")
        return
    except OpenAIError as e:
        logger.warning(f"Assistant failed in LANG mode: {e}")
        await update.message.reply_text("Assistant failed to respond. Please try again later.")
        return

    context.user_data[f"user_lang"] = str(obj["lang_en"]).casefold()
    # await send_html_message(update, context, reply)
    buttons = await load_menu("lang_final")
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text=reply,
        reply_markup=get_menu_buttons(buttons)
    )

