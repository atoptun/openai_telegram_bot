from src.services.chatgpt.openai_client import OpenaiClient
from src.settings.config import OPENAI_API_TOKEN


async def test_text():
    service = OpenaiClient(OPENAI_API_TOKEN)
    reply = await service.ask("what is the capital of Ukraine!")
    assert "kyiv" in reply.casefold()

