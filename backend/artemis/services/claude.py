from anthropic import AsyncAnthropic
from anthropic.types import Message

from artemis.config import settings

claude_client = AsyncAnthropic(
    api_key=settings.anthropic_api_key.get_secret_value(),
    max_retries=5,
)


def get_text_from_response(response: Message) -> str:
    return "".join(block.text for block in response.content if block.type == "text")
