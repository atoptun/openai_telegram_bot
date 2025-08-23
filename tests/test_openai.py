from src.services.chatgpt.client import OpenAIClient
from src.settings.config import config


async def test_ask_simple():
    service = OpenAIClient(config.openai_api_key)
    reply = await service.ask_chat("what is the capital of Ukraine!")
    # print("\nReply: ", reply)
    assert "kyiv" in reply.casefold()


async def test_ask_response():
    service = OpenAIClient(config.openai_api_key)
    reply, resp_id = await service.ask_response("what is the capital of Ukraine!")
    print("\nReply: ", reply, "\nRespId: ", resp_id)
    assert "kyiv" in reply.casefold()

async def test_ask_response_with_prev_response_id():
    service = OpenAIClient(config.openai_api_key)

    message = "what is the capital of France!"
    reply, resp_id = await service.ask_response(message)
    print("\nReply: ", reply, "\nRespId: ", resp_id)

    message = "what is the capital of Ukraine!"
    instructions = "You are helpful assistant. Reply as pirate"
    reply, resp_id = await service.ask_response(message, instructions)
    print("\nReply: ", reply, "\nRespId: ", resp_id)
    assert "capital" in reply.casefold()

    message = "what is the capital of France!"
    reply, resp_id = await service.ask_response(message, prev_response_id=resp_id)
    print("\nReply: ", reply, "\nRespId: ", resp_id)
    assert "capital" in reply.casefold()
