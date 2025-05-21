from abc import ABC, abstractmethod
from typing import Any, Mapping
import httpx
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_serializer

from loguru import logger
from result import Result
from genossdk.data_models.auth import ServiceHeader

from genossdk.data_models.genos import GenOSError, GenOSOutput
from genossdk.prompt.value import AbstractLLMPrompt



# TODO: work with the GenOS team to standardize the model parameter with some common base.
class ModelParameter(BaseModel):
    model_name: str = Field(description="Name of the model to use.", serialization_alias='model_id')
    temperature: float = Field(0.0, description="Temperature to use for the model.", le=1.0, ge=0.0)
    top_k: int = Field(250, description="Top k to use for the model.", ge=0)
    top_p: float = Field(1.0, description="Top p to use for the model.", le=1.0, ge=0.0)
    
    model_config = ConfigDict(protected_namespaces=('pydantic_model_',))

    @abstractmethod
    def ser_model(self) -> Any:
        """ The Parameter Serializer."""
        pass


class BaseLLMModel(ABC):
    def __init__(
        self, model_parameter: ModelParameter, url: HttpUrl, timeout: int = 10
    ):
        self.model_parameter = model_parameter
        self.url = url
        self.timeout = timeout

    # WARN: header contains highly sensitive data, do not log it.
    async def _request(self, prompt: str, headers: Mapping[str, Any]) -> str:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            r = await client.post(str(self.url), data=prompt, headers=headers)
            logger.debug(
                f"response tid={headers.get('intuit_tid', None)} status code: {r.status_code}"
            )
            if r.status_code == httpx.codes.OK:
                return r.text
            else:
                # TODO: this should raise custom exception and to be handled by the caller.
                r.raise_for_status()

    # TODO: currently GenOSError is not a proper error type. We should create a custom error type for this.
    @abstractmethod
    async def acomplete(
        self, prompt: AbstractLLMPrompt, headers: ServiceHeader, tid: str
    ) -> Result[GenOSOutput, GenOSError]:
        pass

    def __str__(self):
        return f"{self.__class__.__name__}(model_parameter={self.model_parameter}, url={self.url}, timeout={self.timeout})"
