from typing import Mapping
from pydantic import ConfigDict, Field, HttpUrl, PrivateAttr
from genossdk.data_models.auth import ServiceHeader
from genossdk.data_models.genos import (
    GenOSError,
    GenOSOutput,
    OpenAIOutput,
)
from uuid import uuid4
from result import Result, Ok, Err
from loguru import logger

# TODO: measure the performance of json vs orjson
import json

from base_model import BaseLLMModel, ModelParameter
from genossdk.prompt.value import StringPromptValue, AbstractLLMPrompt


class OpenAIPrompt(AbstractLLMPrompt[Mapping[str, str]]):  
    """
    This is a basic prompt for OpenAI completions. It is a mapping of system and human prompts.
    If you want to use a more complex prompt, you can subclass this and override the ser_model method.
    """
    system: StringPromptValue
    _system_name: str = PrivateAttr("SYSTEM")
    human: StringPromptValue
    _human_name: str = PrivateAttr("USER")
    
    
    def ser_model(self) -> Mapping[str, str]:
        return {
            f"[{self._system_name}]": str(self.system),
            f"[{self._human_name}]": str(self.human),
        }


class OpenAIModelParameter(ModelParameter):
    max_tokens: int = Field(1_000, description="Max tokens to use for the model.", ge=0,le=32_768)
    frequency_penalty: float = Field(0.0, description="Frequency penalty to use for the model.", ge=0.0)
    presence_penalty: float = Field(0.0, description="Presence penalty to use for the model.", ge=0.0)
    
    model_config = ConfigDict(frozen=True)
    
    def ser_model(self) -> Mapping[str, str]:
        return super().model_dump()


class OpenAICompletionModel(BaseLLMModel):
    def __init__(
        self,
        model_parameter: OpenAIModelParameter,
        url: HttpUrl = HttpUrl(
            "https://genaiig.api.intuit.com/v1/inferencegraphs/completions"
        ),
        timeout: int = 20,
    ):
        super().__init__(model_parameter, url, timeout)

    # TODO: add a decorator to compute the cost of this prompt.
    async def acomplete(
        self, prompt: OpenAIPrompt, headers: ServiceHeader, tid: str = str(uuid4())
    ) -> Result[GenOSOutput[OpenAIOutput], GenOSError]:
        combined_prompt = self.model_parameter.ser_model() | {"prompt": prompt.to_string()}
        final_prompt = {"input": combined_prompt}
        logger.opt(lazy=True).debug(f"{final_prompt=}")
        headers = headers.to_service_header() | {"intuit_tid": tid}
        logger.opt(lazy=True).debug(f"{headers=}")
        response = await self._request(json.dumps(final_prompt), headers=headers)
        logger.opt(lazy=True).debug(f"{response=}")
        try:
            return Ok(GenOSOutput.model_validate_json(response))
        except:
            return Err(GenOSError.model_validate_json(response))
        
    def __str__(self):
        super().__str__()


if __name__ == "__main__":
    p = OpenAIPrompt(system=StringPromptValue(text="You are an super smart AI Assistant"), human=StringPromptValue(text="I bought a book on human rights in the USA with my card."))
    logger.info(f"{p.model_dump()=}")
    m = OpenAIModelParameter(model_name="text-davinci-003")
    logger.info(f"{m.model_dump()=}")


