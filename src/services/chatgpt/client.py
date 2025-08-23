import asyncio
from typing import Callable, Optional, Tuple
from openai import AsyncOpenAI, OpenAIError
from openai.types.beta import Thread
from settings import get_logger
from functools import wraps


logger = get_logger(__name__)


def openai_error_logger(func):
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except OpenAIError as e:
            logger.error(f"OpenAI Error ({func.__name__}): {e}")
            raise
    return wrapper


class OpenAIClient:
    """
    Asynchronous client for interacting with OpenAI Assistants API.

    DEPRECATED
    Provides methods to manage threads and communicate with assistants.
    """

    def __init__(self, openai_api_key: str, model: Optional[str] = "gpt-3.5-turbo", temperature: Optional[float] = 0.2):
        """
        Initializes the OpenAI async client.

        Args:
            openai_api_key (str): OpenAI API key.
            model (str): Model name to use for assistant responses (e.g. "gpt-3.5-turbo").
            temperature (float): Sampling temperature for response creativity.
        """
        self._client = AsyncOpenAI(api_key=openai_api_key)
        self._model = model
        self._temperature = temperature

    @openai_error_logger
    async def ask_response(self,
                           user_message: str,
                           instructions: str = "You are helpful assistant",
                           prev_response_id: Optional[str] = None,
                           model: Optional[str] = None,
                           temperature: Optional[float] = None,
                           ) -> Tuple[str, str]:
        """
        Start new conversation with assistant. Or continue the conversation with assistant using previous response ID.

        Args:
            user_message: user message
            instructions: instructions to role
            prev_response_id: previous response id
            model: model name to use for assistant responses (e.g. "gpt-3.5-turbo").
            temperature: sampling temperature for response creativity.

        Returns:
            Tuple[str, str]: reply_text, response_id

        Raises:
            OpenAIError: If message creation or run execution fails.
        """
        model = model if model else self._model
        temperature = temperature if temperature else self._temperature
        response = await self._client.responses.create(
            model=model,
            temperature=temperature,
            previous_response_id=prev_response_id,
            input=user_message,
            instructions=instructions,
        )
        return response.output_text, response.id

    @openai_error_logger
    async def ask_response_image(self,
                                 image_url: str,
                                 instructions: str = "You are helpful assistant",
                                 model: Optional[str] = "gpt-4.1",
                                 ) -> Tuple[str, str]:
        """
        Start new conversation with assistant. Or continue the conversation with assistant using previous response ID.

        Args:
            image_url: image url or BASE64 data
            instructions: instructions to role
            model: model name to use for assistant responses (e.g. "gpt-3.5-turbo").

        Returns:
            Tuple[str, str]: reply_text, response_id

        Raises:
            OpenAIError: If message creation or run execution fails.
        """
        model = model if model else self._model
        user_input = [
            {
                "role": "user",
                "content": [
                    {"type": "input_text", "text": instructions},
                    {
                        "type": "input_image",
                        "image_url": image_url,
                    },
                ],
            },
        ]

        response = await self._client.responses.create(
            model=model,
            input=user_input,
        )
        return response.output_text, response.id

    @openai_error_logger
    async def ask_chat(self, message: str, prompt: str = "You are helpful assistant") -> str:
        """
        Simple chat to ChatGPT

        Args:
            message: user message
            prompt: system prompt

        Returns:
            str: reply text

        Raises:
            OpenAIError: If message creation or run execution fails.
        """
        response = await self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": message},
            ]
        )
        return response.choices[0].message.content

    @openai_error_logger
    async def create_thread(self) -> Thread:
        """
        Creates a new thread for conversation.

        Returns:
            Thread: The created thread object.

        Raises:
            OpenAIError: If thread creation fails.
        """
        # try:
        thread = await self._client.beta.threads.create()
        logger.info(f"Created thread with ID: {thread.id}")
        return thread
        # except OpenAIError as e:
        #     logger.error(f"OpenAI Error (create_thread): {e}")
        #     raise

    @openai_error_logger
    async def retrieve_thread(self, thread_id: str) -> Thread:
        """
        Retrieves a thread by its ID.

        Args:
            thread_id (str): The ID of the thread to retrieve.

        Returns:
            Thread: The retrieved thread object.

        Raises:
            OpenAIError: If retrieval fails.
        """
        return await self._client.beta.threads.retrieve(thread_id=thread_id)

    @openai_error_logger
    async def delete_thread(self, thread_id: str) -> bool:
        """
        Deletes a thread by its ID.

        Args:
            thread_id (str): The ID of the thread to delete.

        Returns:
            bool: True if deleted successfully, False otherwise.

        Raises:
            OpenAIError: If deletion fails.
        """
        await self._client.beta.threads.delete(thread_id=thread_id)
        logger.info(f"Deleted thread with ID: {thread_id}")
        return True

    @openai_error_logger
    async def ask_thread(self, assistant_id: str, thread_id: str, user_message: str, max_retries: int = 3) -> str:
        """
        Sends a user message to an assistant and retrieves the response.

        If there is an active run on the thread, it waits until it completes.
        Implements retry logic for transient server errors.

        Args:
            assistant_id (str): ID of the assistant to run.
            thread_id (str): ID of the conversation thread.
            user_message (str): User's message to send.
            max_retries (int): Number of retry attempts for failed runs.

        Returns:
            str: Assistant's reply as plain text.

        Raises:
            OpenAIError: If message creation or run execution fails.
        """
        runs = await self._client.beta.threads.runs.list(thread_id=thread_id, limit=1)
        latest_run = runs.data[0] if runs.data else None

        if latest_run and latest_run.status in ["queued", "in_progress"]:
            logger.info(f"Waiting for previous run {latest_run.id} to complete...")
            while latest_run.status in ["queued", "in_progress"]:
                await asyncio.sleep(1)
                latest_run = await self._client.beta.threads.runs.retrieve(
                    thread_id=thread_id,
                    run_id=latest_run.id
                )
            if latest_run.status == "failed":
                raise OpenAIError(f"Previous run failed: {latest_run.last_error}")

        await self._client.beta.threads.messages.create(
            thread_id=thread_id,
            role="user",
            content=user_message
        )

        for attempt in range(1, max_retries + 1):
            run = await self._client.beta.threads.runs.create(
                thread_id=thread_id,
                assistant_id=assistant_id,
                model=self._model,
                temperature=self._temperature
            )

            while run.status in ["queued", "in_progress"]:
                await asyncio.sleep(1)
                run = await self._client.beta.threads.runs.retrieve(
                    thread_id=thread_id,
                    run_id=run.id
                )

            if run.status == "completed":
                break

            if run.status == "failed":
                error_code = getattr(run.last_error, "code", "")
                error_msg = getattr(run.last_error, "message", "")
                logger.warning(f"Run attempt {attempt} failed: {error_code} - {error_msg}")

                if error_code == "server_error" and attempt < max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise OpenAIError(f"Run failed: {run.last_error}")

        messages = await self._client.beta.threads.messages.list(thread_id=thread_id)
        for message in messages.data:
            if message.role == "assistant":
                for content in message.content:
                    if content.type == "text":
                        return content.text.value

        return ""

