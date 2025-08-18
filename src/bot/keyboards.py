from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardMarkup,
    KeyboardButton
)


def get_menu_buttons(buttons: dict[str, str]) -> InlineKeyboardMarkup:
    """
    Creates an inline keyboard markup from a dictionary of button commands and labels.
    """
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(text=label, callback_data=command)]
        for command, label in buttons.items()
    ])


def get_quiz_answer_keyboard(options: list[str]) -> ReplyKeyboardMarkup:
    """
    Creates a reply keyboard markup for quiz answer options.
    """
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(option)] for option in options],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder="Choose your answer"
    )
