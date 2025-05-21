# Defines the result model from inference graph call of the api.
from typing import Any, Generic, TypeVar
from pydantic import BaseModel


class Choice(BaseModel):
    text: str
    index: int
    logprobs: Any  # TODO: understand what this value should be? it is Nullable.
    finish_reason: str


class Usage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int


class SafetyAttributes(BaseModel):
    scores: list[float]
    blocked: bool
    categories: list[str]


class CitationMetadata(BaseModel):
    citations: list[str]


class Prediction(BaseModel):
    safetyAttributes: SafetyAttributes
    content: str
    citationMetadata: CitationMetadata


class OutputTokenCount(BaseModel):
    totalTokens: int
    totalBillableCharacters: int


class InputTokenCount(BaseModel):
    totalBillableCharacters: int
    totalTokens: int


class TokenMetadata(BaseModel):
    outputTokenCount: OutputTokenCount
    inputTokenCount: InputTokenCount


class Metadata(BaseModel):
    tokenMetadata: TokenMetadata

# Output of the LLM models.  
# TODO: work with the GenOS team to standardize the output format with some common base.
class OpenAIOutput(BaseModel):
    id: str
    object: str
    created: int
    model: str
    choices: list[Choice]
    usage: Usage


class Palm2Output(BaseModel):
    predictions: list[Prediction]
    metadata: Metadata
    model: str


class BedrockOutput(BaseModel):
    completion: str
    stop_reason: str

OutputT = TypeVar("OutputT", Palm2Output, OpenAIOutput, BedrockOutput)


class GenOSOutput(BaseModel, Generic[OutputT]):
    output: OutputT


class GenOSError(BaseModel):
    error: str
