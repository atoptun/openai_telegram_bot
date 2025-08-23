from openai import OpenAIError
from telegram import Update
from telegram.ext import ContextTypes

from bot.message_sender import send_html_message
from bot.resource_loader import load_prompt
from bot.utils.lang import update_prompt_lang
from db.enums import SessionMode, MessageRole
from services import OpenAIClient
from settings import config, get_logger
import base64
from io import BytesIO


logger = get_logger(__name__)


async def image_description_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles user images in IMAGE_DESC mode.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Raises:
        openai.OpenAIError: If the assistant fails to process the message or respond.
    """
    mode = context.user_data.get("mode")
    if mode != SessionMode.IMAGE_DESC.value:
        return

    if not update.message.photo:
        await update.message.reply_text("The photo not found. Please try again.")
        return

    photo = update.message.photo[1]
    file = await context.bot.get_file(photo.file_id)
    file_mem = BytesIO()
    await file.download_to_memory(out=file_mem)
    file_mem.seek(0)
    image_base64 = base64.b64encode(file_mem.read()).decode("utf-8")
    image_data_url = f"data:image/jpeg;base64,{image_base64}"

    prompt = await load_prompt("image_desc")
    prompt = update_prompt_lang(prompt, context)
    openai_client: OpenAIClient = context.bot_data["openai_client"]
    try:
        reply, resp_id = await openai_client.ask_response_image(
            image_url=image_data_url,
            instructions=prompt,
            model="gpt-4.1",
        )
    except OpenAIError as e:
        logger.error(f"Assistant failed in IMAGE_DESC mode: {e}")
        await update.message.reply_text("Assistant failed to respond. Please try again later.")
        return

    await send_html_message(update, context, reply)


