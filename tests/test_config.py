from src.settings.config import TELEGRAM_BOT_TOKEN, OPENAI_API_TOKEN


def test_read_config():
    assert TELEGRAM_BOT_TOKEN is not None
    assert OPENAI_API_TOKEN is not None

