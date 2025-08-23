import asyncio
import json
import aiofiles
from settings import config
import inspect
from typing import Any, Callable


async def load_message(name: str) -> str:
    """
    Loads a message from resources.
    """
    path = config.path_to_messages / f"{name}.html"
    async with aiofiles.open(path, mode="r", encoding="utf-8") as file:
        return await file.read()


async def load_image(name: str) -> bytes:
    """
    Loads an image from resources.
    """
    path = config.path_to_images / f"{name}.jpg"
    async with aiofiles.open(path, mode="rb") as file:
        return await file.read()


async def load_menu(name: str) -> dict:
    """
    Loads a menu from resources.
    """
    path = config.path_to_menus / f"{name}.json"
    async with aiofiles.open(path, encoding="utf-8") as file:
        content = await file.read()
        return json.loads(content)

def load_menu_sync(name: str) -> dict:
    """
    Loads a menu from resources.
    """
    return run_sync(load_menu, name)
    # path = config.path_to_menus / f"{name}.json"
    # with aiofiles.open(path, encoding="utf-8") as file:
    #     content = file.read()
    #     return json.loads(content)


async def load_prompt(name: str) -> str:
    """
    Loads a prompt from resources.
    """
    path = config.path_to_prompts / f"{name}.txt"
    async with aiofiles.open(path, mode="r", encoding="utf-8") as file:
        return await file.read()


def run_sync(func: Callable, *args, **kwargs) -> Any:
    if inspect.iscoroutinefunction(func):  # if async def
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        if loop.is_running():
            future = asyncio.run_coroutine_threadsafe(func(*args, **kwargs), loop)
            return future.result()
        else:
            return loop.run_until_complete(func(*args, **kwargs))
    else:
        return func(*args, **kwargs)  # if def
