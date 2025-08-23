from src.settings.config import config


def test_read_config():
    assert config.tg_bot_api_key is not None
    assert config.openai_api_key is not None

