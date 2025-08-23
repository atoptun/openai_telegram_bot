from openai import OpenAIError
from telegram import Update, ReplyKeyboardRemove, ReplyKeyboardMarkup
from telegram.ext import ContextTypes

from bot.message_sender import send_html_message
from bot.resource_loader import load_prompt, load_menu
from db.enums import SessionMode
from services import OpenAIClient
from settings import get_logger, config


logger = get_logger(__name__)


async def handle_talk_person_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the talk person selection.

    Args:
        update (telegram.Update): The update triggered by a callback query.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): The context object containing bot data and user session state.

    Raises:
        RuntimeError: If OpenAI fails to respond or returns invalid JSON after retries.

    Side Effects:
        - Creates or reuses an OpenAI thread.
        - Saves user query and assistant reply to the database.
        - Saves quiz questions and state to context.user_data.
        - Sends the first question and answer options to the user.
    """
    mode = context.user_data.get("mode")
    if mode != SessionMode.TALK.value:
        return

    query = update.callback_query

    person = query.data.replace("talk_", "")
    tg_user_id = query.from_user.id

    openai_client: OpenAIClient = context.bot_data["openai_client"]

    # lang = context.user_data.get("user_lang", "english")
    # user_message = f"Speak to the user in {lang}."
    user_message = "Speak to the user"

    prompt = await load_prompt(f"talk_{person}")

    prev_resp_id = context.user_data.get(f"talk_{person}_prev_resp_id")
    try:
        reply, resp_id = await openai_client.ask_response(
            user_message=user_message,
            instructions=prompt,
            prev_response_id=prev_resp_id,
            temperature=config.openai_model_talk_mode_temperature,
        )
    except OpenAIError as e:
        logger.warning(f"Assistant failed in TALK mode: {e}")
        await update.message.reply_text("Assistant failed to respond. Please try again later.")
        return

    context.user_data[f"talk_{person}_prev_resp_id"] = resp_id
    context.user_data[f"talk_person"] = person

    people = await load_menu("talk_people")
    if person not in people:
        for key in ["mode", f"talk_{person}", f"talk_{person}_prev_resp_id"]:
            context.user_data.pop(key, None)
        await send_html_message(update, context, "Something went wrong. Person not found. Return to \\start")
        return

    person_data = people[person]
    reply = f"{person_data["name"]} - {person_data["description"]}\n{reply}"
    await send_html_message(update, context, reply)

    await query.answer()


async def handle_talk_conversation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the talk conversation.

    Args:
        update (telegram.Update): The update triggered by a callback query.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): The context object containing bot data and user session state.

    Raises:
        RuntimeError: If OpenAI fails to respond or returns invalid JSON after retries.
    """
    mode = context.user_data.get("mode")
    if mode != SessionMode.TALK.value:
        return

    query = update.callback_query

    person = context.user_data.get(f"talk_person")
    if not person:
        await context.bot.send_message(
            chat_id=query.message.chat.id,
            text="Choose the person to talk:",
        )
        await query.answer()
        return

    openai_client: OpenAIClient = context.bot_data["openai_client"]

    lang = context.user_data.get("user_lang", "english")
    # user_message = f"Speak to the user in {lang}."
    user_message = update.message.text

    prompt = await load_prompt(f"talk_{person}")

    prev_resp_id = context.user_data.get(f"talk_{person}_prev_resp_id")

    try:
        reply, resp_id = await openai_client.ask_response(
            user_message=user_message,
            instructions=prompt,
            prev_response_id=prev_resp_id,
            temperature=config.openai_model_talk_mode_temperature,
        )
    except OpenAIError as e:
        logger.warning(f"Assistant failed in TALK mode: {e}")
        await update.message.reply_text("Assistant failed to respond. Please try again later.")
        return

    context.user_data[f"talk_{person}_prev_resp_id"] = resp_id
    await send_html_message(update, context, reply)

