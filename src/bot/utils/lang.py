from telegram.ext import ContextTypes


def update_prompt_lang(prompt: str, context: ContextTypes.DEFAULT_TYPE):
    """
    Adds lang instruction to prompt

    Args:
        prompt (str): Prompt text.
        context (telegram.ext.ContextTypes.DEFAULT_TYPE): Context object containing bot and user data.

    Returns:
        str: new prompt with lang instruction
    """
    lang = context.user_data.get("user_lang", "english")
    prompt += f"\nAnswer in {lang}"
    return prompt
