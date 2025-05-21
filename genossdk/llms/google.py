from typing import Any, Mapping
from uuid import uuid4
from pydantic import ConfigDict, Field, HttpUrl
from pydantic.alias_generators import to_camel


from result import Result, Ok, Err
from loguru import logger

# TODO: measure the performance of json vs orjson
import json
from genossdk.data_models.auth import ServiceHeader
from genossdk.data_models.genos import GenOSError, GenOSOutput, Palm2Output

from genossdk.llms.base_model import BaseLLMModel, ModelParameter
from genossdk.prompt.value import AbstractLLMPrompt


class Palm2ModelParameter(ModelParameter):
    model_name: str = Field("text-bison", description="Name of the model to use.", serialization_alias='model')
    max_output_tokens: int = Field(1024, description="Max tokens to use for the model.", ge=1)  
    
    model_config = ConfigDict(frozen=True, alias_generator=to_camel)

    def ser_model(self) -> Mapping[str, Any]:
        params = super().model_dump(by_alias=True, exclude_none=True, exclude={"model_name",})
        return {"model": self.model_name, "parameters": params}
        
    

class Palm2CompletionModel(BaseLLMModel):
    def __init__(
        self,
        model_parameter: Palm2ModelParameter,
        timeout: int = 20,
        url: HttpUrl = HttpUrl(
            "https://genaiig.api.intuit.com/v1/inferencegraphs/gcp/text"
        ),
    ):
        super().__init__(model_parameter, url, timeout)

    # TODO: add a decorator to compute the cost of this prompt.
    async def acomplete(
        self, prompt: AbstractLLMPrompt, headers: ServiceHeader, tid: str = str(uuid4())
    ) -> Result[GenOSOutput[Palm2Output], GenOSError]:
        combined_prompt = self.model_parameter.ser_model() | {
            "prompt": prompt.ser_model()
        }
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
        return super().__str__()


if __name__ == "__main__":
    import os, uuid, asyncio
    
    p = Palm2ModelParameter(model_name="text-bison", top_p=0.8, top_k=40)

    logger.info(f"{p=}")
    logger.info(f"{p.ser_model()=}")

