from typing import Any, Mapping
from uuid import uuid4
from pydantic import ConfigDict, Field, HttpUrl
from result import Result, Ok, Err
from loguru import logger
import json

# TODO: replace this with the header once it is contributed back to access team
from genossdk.data_models.auth import ServiceHeader
from genossdk.data_models.genos import (
    GenOSError,
    GenOSOutput,
    BedrockOutput,
)
from genossdk.llms.base_model import BaseLLMModel, ModelParameter
from genossdk.prompt.value import AbstractLLMPrompt, StringPromptValue

# see https://docs.anthropic.com/claude/reference/complete_post for parameter details
class AnthorpicModelParameter(ModelParameter):
    
    max_tokens_to_sample: int = Field(256, description="Max tokens to use for the model.", ge=1)
    stop_sequences: tuple[str] = Field(("\n\nHuman:",), description="Stop sequences to use for the model.")
    metadata: Mapping[str, str] = Field({"user_id": uuid4().hex}, description="Metadata to use for the model.")
    
    model_config = ConfigDict(frozen=True)
    
    def ser_model(self) -> Mapping[str, Any]:
        return super().model_dump(by_alias=True, exclude_none=True, exclude={"metadata",})


class AnthorpicCompletionModel(BaseLLMModel):
    def __init__(self, model_parameter: AnthorpicModelParameter, url: HttpUrl = HttpUrl("https://genaiig.api.intuit.com/v1/inferencegraphs/bedrock/generate"), timeout:int=20):
        super().__init__(model_parameter, url=url, timeout=timeout)

    # TODO: add a decorator to compute the cost of this prompt.
    async def acomplete(self, prompt: AbstractLLMPrompt, headers: ServiceHeader, tid:str = str(uuid4())) -> Result[GenOSOutput[BedrockOutput], GenOSError]:
        # TODO: Work with GenOS team to standarize the prompt input. 
        combined_prompt = {"input": self.model_parameter.ser_model() | {"prompt": prompt.ser_model()}}
        final_prompt =  combined_prompt | {
            "pre-filter-pii": {
                "sensitivityLevel": "SECRET",
                "confidenceLevel": "LIKELY",
            },
        }
        logger.opt(lazy=True).debug(f"{final_prompt=}")
        headers = headers.to_service_header() | {"intuit_tid": tid}
        logger.opt(lazy=True).debug(f"{headers=}")
        response = await self._request(json.dumps(final_prompt), headers=headers)
        logger.opt(lazy=True).debug(f"response={response}")
        try:
            return Ok(GenOSOutput.model_validate_json(response))
        except:
            return Err(GenOSError.model_validate_json(response))


if __name__ == "__main__":
    import os, uuid, asyncio
    p = AnthorpicModelParameter(model_name="anthropic.claude-v1")
    logger.info(f"{p=}")
    logger.info(f"{p.ser_model()=}")
