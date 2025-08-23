from bot.handlers.lang_handler import handle_lang_selection
from settings.config import config
from telegram import Update
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters
)
from bot.commands import start, random, gpt, quiz, talk, lang, image_desc
from bot.handlers.message_router import message_router, photo_router
from bot.handlers.quiz_handler import handle_quiz_topic_selection
from bot.handlers.talk_handler import handle_talk_person_selection
from bot.resource_loader import load_menu, load_menu_sync
# from db.initializer import DatabaseInitializer
# from db.repository import GptThreadRepository
from services import OpenAIClient


def main():
    """
    Starts the Telegram bot application.

    This function performs the following steps:
    - Initializes the SQLite database for GPT sessions and messages.
    - Creates an OpenAI client instance for communication with assistants.
    - Registers all command, message, and callback query handlers for the bot.
    - Starts polling Telegram for updates.

    Handlers:
        - /start: Opens the main menu with available features.
        - /random: Sends a random technical fact from the assistant.
        - /gpt: Enters GPT chat mode, allowing users to ask questions.
        - /talk: Launches the talk mode with person selection.
        - /quiz: Launches the quiz mode with topic selection.

        - message_router: Routes user text input to GPT, quiz or talk mode depending on session.
        - CallbackQueryHandler with patterns:
            - ^start$: Reopens main menu.
            - ^random$: Triggers another fact.
            - ^quiz_(python|javascript|docker|web)$: Starts quiz generation for the selected topic.
            - ^talk_(<people_list>)$: The conversation with selected person.

    Environment:
        Requires configuration values from the `config`:
            - OpenAI API key and model name
            - Telegram bot token

    Raises:
        RuntimeError: If the bot fails to initialize or connect to the Telegram API.
    """
    # db_initializer = DatabaseInitializer(config.path_to_db)
    # db_initializer.create_tables()
    #
    # thread_repository = GptThreadRepository(config.path_to_db)

    openai_client = OpenAIClient(
        openai_api_key=config.openai_api_key,
        model=config.openai_model,
        temperature=config.openai_model_temperature
    )

    app = ApplicationBuilder().token(config.tg_bot_api_key).build()

    app.bot_data["openai_client"] = openai_client
    # app.bot_data["thread_repository"] = thread_repository

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("lang", lang))
    app.add_handler(CommandHandler("random", random))
    app.add_handler(CommandHandler("gpt", gpt))
    app.add_handler(CommandHandler("talk", talk))
    app.add_handler(CommandHandler("quiz", quiz))
    app.add_handler(CommandHandler("image_desc", image_desc))

    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), message_router))
    app.add_handler(MessageHandler(filters.PHOTO, photo_router))

    app.add_handler(CallbackQueryHandler(start, pattern="^start$"))
    app.add_handler(CallbackQueryHandler(random, pattern="^random$"))
    app.add_handler(CallbackQueryHandler(handle_quiz_topic_selection, pattern="^quiz_(python|javascript|docker|web)$"))

    talk_people = load_menu_sync("talk_people")
    list_people = "|".join([key for key in talk_people.keys()])
    app.add_handler(CallbackQueryHandler(handle_talk_person_selection, pattern=f"^talk_({list_people})$"))
    # app.add_handler(CallbackQueryHandler(handle_talk_person_selection, pattern=f"^talk_.*$"))

    langs = load_menu_sync("lang")
    lang_list = "|".join([str(key).removeprefix("lang_") for key in langs.keys()])
    app.add_handler(CallbackQueryHandler(handle_lang_selection, pattern=f"^lang_({lang_list})$"))
    # app.add_handler(CallbackQueryHandler(handle_lang_selection, pattern=f"^lang_.*$"))

    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
