
from abc import ABC, abstractmethod
from typing import Any, Generic, Mapping, TypeVar

from pydantic import BaseModel, ConfigDict, model_serializer

T = TypeVar("T")

class PromptValue(ABC, Generic[T]):
    """Base abstract class for inputs to any language model.

    PromptValues can be converted to both LLM (pure text-generation) inputs and
        ChatModel inputs.
    """

    @abstractmethod
    def dump_prompt(self) -> T:
        """Return prompt value as string."""


class StringPromptValue(PromptValue[str]):
    """String prompt value."""

    text: str
    """Prompt text."""
    def __init__(self, text: str) -> None:
        """Initialize the prompt value."""
        self.text = text

    def dump_prompt(self) -> str:
        """Return prompt as string."""
        return self.text
    
    def __str__(self) -> str:
        return self.dump_prompt()
    

T = TypeVar("T", str, Mapping[Any, Any])


class AbstractLLMPrompt(BaseModel, Generic[T]):
    """Base abstract class for LLM inputs."""

    model_config = ConfigDict(arbitrary_types_allowed=True)
    
    @abstractmethod
    def ser_model(self) -> T:
        """The Prompt Serializer."""


# TODO: what do these classes looks like?
class SimpleLLMPrompt(AbstractLLMPrompt[str]):
    pass 

class MappingLLMPrompt(AbstractLLMPrompt[Mapping[str, str]]):
    pass
