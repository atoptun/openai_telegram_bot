from openai import OpenAIError
from telegram import Update
from telegram.ext import ContextTypes
from bot.keyboards import get_menu_buttons
from bot.message_sender import send_html_message, send_image_bytes, show_menu
from bot.resource_loader import load_message, load_image, load_menu, load_prompt
from bot.utils.decorators import with_clean_keyboard
from bot.utils.lang import update_prompt_lang
from db.enums import SessionMode, MessageRole
# from bot.utils.openai_threads import get_or_create_thread_id
# from db.repository import GptThreadRepository
from services import OpenAIClient
from settings import config, get_logger


logger = get_logger(__name__)


@with_clean_keyboard
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /start command and displays the main menu.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Raises:
        openai.OpenAIError: If the assistant fails to respond or run the completion.

    Returns:
        None
    """
    context.user_data["mode"] = None

    text = await load_message("main")
    image_bytes = await load_image("main")
    menu_commands = await load_menu("main")

    menu_list = "\n".join([ f"{index+1}. /{item[0]} -- {item[1]}" for index, item in enumerate(menu_commands.items())])
    text += menu_list

    await send_image_bytes(update=update, context=context, image_bytes=image_bytes)
    await send_html_message(update=update, context=context, text=text)
    await show_menu(update=update, context=context, commands=menu_commands)
    update.callback_query and await update.callback_query.answer()


@with_clean_keyboard
async def lang(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /lang command

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Raises:
        openai.OpenAIError: If the assistant fails to respond or run the completion.
    """
    intro = await load_message("lang")
    image_bytes = await load_image("lang")
    menu_commands = await load_menu("lang")

    await send_image_bytes(update, context, image_bytes)
    await send_html_message(update, context, intro)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="List of available languages:",
        reply_markup=get_menu_buttons(menu_commands)
    )
    context.user_data["mode"] = SessionMode.LANG.value


@with_clean_keyboard
async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /random command to fetch a surprising technical fact.

    Ensures the user has a dedicated OpenAI thread for the random mode.
    Sends a technical trivia fact using the assistant, formats the response, and logs it to the database.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Raises:
        openai.OpenAIError: If the assistant fails to respond or run the completion.

    Side Effects:
        - Sends a formatted fact as an HTML message and image.
        - Records the user message and assistant reply in the database.
        - Creates a new OpenAI thread if one doesn't exist.
        - Resets context.user_data["mode"] to None.
    """
    context.user_data["mode"] = SessionMode.RANDOM.value

    intro = await load_message("random")
    prompt = await load_prompt("random")
    # prompt = update_prompt_lang(prompt, context)
    image_bytes = await load_image("random")
    menu_commands = await load_menu("random")

    openai_client: OpenAIClient = context.bot_data["openai_client"]
    prev_resp_id = context.user_data.get("random_prev_resp_id", None)

    tg_user_id = update.effective_user.id
    mode = SessionMode.RANDOM.value
    user_message = "Give me a random interesting fact. Don’t repeat any facts in this conversation."
    try:
        reply, resp_id = await openai_client.ask_response(
            user_message=update_prompt_lang(user_message, context),
            instructions=prompt,
            prev_response_id=prev_resp_id,
            temperature=config.openai_model_random_mode_temperature,
        )
    except OpenAIError as e:
        logger.warning(f"Assistant failed in /random: {e}")
        await update.message.reply_text("Assistant failed to respond. Please try again later.")
        update.callback_query and await update.callback_query.answer()
        return

    context.user_data["random_prev_resp_id"] = resp_id
    combined = f"{intro}\n\n{reply}"

    await send_image_bytes(update=update, context=context, image_bytes=image_bytes)
    await send_html_message(update=update, context=context, text=combined)
    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Use the button below to return to the main menu:",
        reply_markup=get_menu_buttons(menu_commands)
    )
    update.callback_query and await update.callback_query.answer()


@with_clean_keyboard
async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /gpt command and prepares the bot for GPT chat mode.

    Sends the introductory message and image for GPT mode and activates it for the user.
    This enables the user to start chatting with the short-response assistant.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Side Effects:
        - Sends the GPT welcome image and message.
        - Displays GPT-specific menu buttons.
        - Sets context.user_data["mode"] to SessionMode.GPT.
    """
    intro = await load_message("gpt")
    image_bytes = await load_image("gpt")
    menu_commands = await load_menu("gpt")

    await send_image_bytes(update, context, image_bytes)
    await send_html_message(update, context, intro)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Now you can ask me anything 👇",
        reply_markup=get_menu_buttons(menu_commands)
    )

    context.user_data["mode"] = SessionMode.GPT.value


async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /quiz command and prepares the bot for quiz mode.

    Sends an introductory message and image for the quiz mode and displays a list
    of quiz topic options. This prepares the user to select a topic and begin the quiz.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Side Effects:
        - Sends the quiz welcome image and description.
        - Displays buttons for selecting quiz topics (e.g. Python, JavaScript, Docker).
    """
    intro = await load_message("quiz")
    image_bytes = await load_image("quiz")
    menu_commands = await load_menu("quiz")

    await send_image_bytes(update, context, image_bytes)
    await send_html_message(update, context, intro)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="Choose a quiz topic to begin 🧠",
        reply_markup=get_menu_buttons(menu_commands)
    )

    context.user_data["mode"] = SessionMode.QUIZ.value


@with_clean_keyboard
async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /talk command and prepares the bot for talk mode.

    Sends an introductory message and image for the talk mode and displays a list
    of people options. This prepares the user to select a person and begin the talk.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Side Effects:
        - Sends the talk welcome image and description.
        - Displays buttons for selecting people.
    """
    intro = await load_message("talk")
    image_bytes = await load_image("talk")
    talk_people = await load_menu("talk_people")

    menu_commands = {f"talk_{key}": str(value["name"]) for key, value in talk_people.items()}

    await send_image_bytes(update, context, image_bytes)
    await send_html_message(update, context, intro)

    await context.bot.send_message(
        chat_id=update.effective_chat.id,
        text="<i>List of available personalities:</i> 🧠",
        parse_mode="HTML",
        reply_markup=get_menu_buttons(menu_commands)
    )
    context.user_data["mode"] = SessionMode.TALK.value


@with_clean_keyboard
async def image_desc(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles the /image_desc command and prepares the bot for talk mode.

    Sends an introductory message and image for the talk mode and displays a list
    of people options. This prepares the user to select a person and begin the talk.

    Args:
        update (telegram.Update): The incoming update from the Telegram user.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.
    """
    intro = await load_message("image_desc")
    image_bytes = await load_image("image_desc1")

    await send_image_bytes(update, context, image_bytes)
    await send_html_message(update, context, intro)

    context.user_data["mode"] = SessionMode.IMAGE_DESC.value
