from typing import Any, Literal, Mapping
from pydantic import BaseModel, ConfigDict, PrivateAttr, field_validator
from loguru import logger

from genossdk.prompt.formatter import FStringPromptFormatter, Jinja2PromptFormatter, PromptFormatter
from genossdk.prompt.value import StringPromptValue


# TODO: this is a temporary object for what we need to get started. We should have a more complete object that can be used for all the different types of prompts.
# need to rewrite this given each abstract prompt LLM has different requirements.
class BasePromptTemplate(BaseModel):
    """A base prompt template that assumes the user is input a question for completion

    Args:
        BaseModel (_type_): _description_
        task_prefix: str, default "[Input]"
            the string to prefix the actual user input. serves as a logical separated of sections for the LLM default "### Input:"
        task : str
            Input for the task. This field is required.
        output_format : str, default None
            Output prefix for the task.
        output_format_prefix: str, default "[Output Format]"
            Output format prefix for the task.
        sep : str, default "\n"
            Separator used to join different parts of the prompt. This is a private variable for internal use only.


    Raises:
        ValueError: When required input variable is None, error is raised since it is required.

    Returns:
        BasePromptTemplate: a type of `BaseModel` object
    """
    task: str
    task_prefix: str = "[Task]"
    output_format_prefix: str = "[Output Format]"
    output_format: str | None = None
    
    # template internal variables
    _sep: str = PrivateAttr("\n")
    
    def __init__(self, *, 
                task:str="",
                task_prefix:str = "[Task]",
                output_format:str | None = None,
                output_format_prefix:str = "[Output Format]",
                sep:str = '\n',
                **kwargs: Mapping[str, Any]):
        super().__init__(task=task, task_prefix=task_prefix, output_format=output_format, output_format_prefix=output_format_prefix)
        self._sep = sep
    
    @field_validator("task")
    def validate_task(cls, v):
        if v is None or v == "":
            raise ValueError("task cannot be None")
        return v
    
    def _prep_field(self, field_name:str, default:str = "") -> str:
        format_str = getattr(self, f"{field_name}_prefix", "")
        value = getattr(self, field_name, "")
        if not value:
            return default
        else:
            return self._sep.join([
                format_str,
                value
            ])
    
    def _prep_format(self) -> str:
        """Prepare the format string."""
        parts = []
        task = self._prep_field("task")
        output_format = self._prep_field("output_format")
        if task:
            parts.append(task)
        if output_format:
            parts.append("")
            parts.append(output_format)       
        return self._sep.join(parts)
    
    def format(self, **kwargs: Mapping[str, Any]) -> StringPromptValue:
        """Format the template using the given kwargs."""
        prompt = self._prep_format()
        return StringPromptValue(text=prompt)

class CompletionPromptTemplate(BasePromptTemplate):
    """a simple completion prompt template that doesn't take any paramters to be subsistued during formatting.
    Task, Instruction, Context, Input
    Instruction, Context, Example, Constraints

    Args:
        BasePromptTemplate (_type_): _description_
        instruction_prefix: str
            a prefix string for instruction prompt.
        instruction: str
            the actual instruction for LLM to behave.
        context_prefix: str
            a prefix string for the context prompt.
        context: str
            the background information or situation that surrounds a task.  We can also put in the N-Shot example in this string.
        task_prefix: str
            a prefix string for the task prompt.
        task:
            the specific action or process that we want the LLM to perform.

    Returns:
        CompletionPromptTemplate: a type of `BaseModel` object
    """

    instruction_prefix: str = "[Instruction]"
    instruction: str | None = None
    context_prefix: str = "[Context]"
    context: str | None = None
    
    def __init__(self, *, 
                instruction:str | None = None,
                instruction_prefix:str = "[Instruction]",
                context:str | None = None,
                context_prefix:str = "[Context]",
                **kwargs: Mapping[str, Any]):
        super().__init__(**kwargs)
        self.instruction = instruction
        self.instruction_prefix = instruction_prefix
        self.context = context
        self.context_prefix = context_prefix

    def _prep_format(self) -> str:
        instruction = self._prep_field("instruction")
        context = self._prep_field("context")
        task = super()._prep_format()
        parts = [instruction, ""] if instruction else []
        if context:
            parts.append(context)
            parts.append("")
        parts.append(task)
        return self._sep.join(parts)

    def format(self, **kwargs: Mapping[str, Any]) -> StringPromptValue:
        """Format the template using the given kwargs."""
        prompt = self._prep_format()
        return StringPromptValue(text=prompt)


class PromptTemplate(CompletionPromptTemplate):
    """Prompt template class to represent a complete prompt to be used by a LLM

    Args:
        CompletionPromptTemplate (_type_): _description_

    Raises:
        ValueError: raised when formatter is not avaliable.

    Returns:
        PromptTemplate: a type of `BaseModel` object
    """
    
    _formatter: Literal["f-string", "jinja2"] = PrivateAttr("f-string")
    _strict: bool = PrivateAttr(True)


    model_config: ConfigDict = ConfigDict(
        arbitrary_types_allowed=True,
    )
    # TODO: file a bug report for pydantic, Literal type should throw exception when invalid value is passed in for PrivateAttr.
    def __init__(self, *,
                formatter: Literal["f-string", "jinjia2"] = "f-string", 
                strict: bool = True, 
                **data: Mapping[str, Any]):
        super().__init__(**data)
        self._formatter = formatter
        self._strict = strict
    
    def _resolve_formatter(self) -> PromptFormatter:
        match self._formatter:
            case "f-string":
                logger.debug(f"Using f-string formatter with strict={self._strict}")
                return FStringPromptFormatter(self._strict)
            case "jinja2":
                logger.debug(f"Using jinja2 formatter with strict={self._strict}")
                return Jinja2PromptFormatter(self._strict)
            case _:
                logger.error(f"Invalid template formatter: {self._formatter}")
                raise ValueError(f"Invalid template formatter: {self._formatter}")
    
    def format(self, **kwargs: Mapping[str, Any]) -> StringPromptValue:
        """Format the template using the given kwargs."""
        formatter = self._resolve_formatter()  
        prompt = super()._prep_format()
        return StringPromptValue(text=formatter(prompt, **kwargs).strip())


class _ShotPromptTempalteMixin(BaseModel):
    examples: list[str] | None = None
    example_prefix: str = "[Example "
    example_postfix: str ="]"
    
    model_config = ConfigDict(extra='forbid', arbitrary_types_allowed=True)
    
    def get_example_prompt(self) -> list[str]:
        result = []
        if self.examples is not None:
            for i, example in enumerate(self.examples):
                result.append(f"{self.example_prefix}{i+1}{self.example_postfix}{self._sep}{example}")
        return result
    
    
class ShotPromptTemplate(_ShotPromptTempalteMixin, PromptTemplate):
    
    def __init__(self, *, 
                examples: list[str] | None = None,
                example_prefix: str = "[Example ",
                example_postfix: str ="]",
                **kwargs: Mapping[str, Any]):
        super().__init__(**kwargs)
        self.examples = examples
        self.example_prefix = example_prefix
        self.example_postfix = example_postfix
    
    def _prep_format(self) -> str:
        instruction = self._prep_field("instruction")
        context = self._prep_field("context")
        task = self._prep_field("task")
        examples = self._sep.join(self.get_example_prompt())
        output_format = self._prep_field("output_format")
        parts = [instruction, ""] if instruction else []
        if context:
            parts.append(context)
            parts.append("")
        if examples:
            parts.append(examples)
            parts.append("")
        parts.append(task)
        if output_format:
            parts.append("")
            parts.append(output_format)
        return self._sep.join(parts)
    
    def format(self, **kwargs: Mapping[str, Any]) -> StringPromptValue:
            """Format the template using the given kwargs."""
            formatter = self._resolve_formatter()  
            prompt = self._prep_format()
            return StringPromptValue(text=formatter(prompt, **kwargs).strip())



if __name__ == "__main__":
    
    p = BasePromptTemplate(task="Extract the following field from this text: xxxxx")
    logger.info(p.format())
    
    p = CompletionPromptTemplate(instruction="LLM", task="Hello, word!", output_format="Output as JSON")
    logger.info(p.format())
    
    p = CompletionPromptTemplate(instruction="LLM", task="Hello, word!", context="super large context", output_format="Output as JSON")
    logger.info(p.format())

    p = PromptTemplate(task="Hello {name}!")
    logger.info(p.format(name="World"))

    p = PromptTemplate(
        task="Hello, {{ name }}!",
        formatter="jinja2",
        strict=False,
    )
    logger.info(p.format(name="World", age=100))

    p = BasePromptTemplate(input='Hello, {{ name }}!', template_format="jinja2", template_formatter=Jinja2PromptFormatter(True))
    logger.info(p.format(name="World", age=100))

    p = ShotPromptTemplate(
        instruction="LLM",
        task="Hello, {{ name }}!",
        examples=["example text 1", "example text 2", "example text 3"],
        formatter="jinja2",
        strict=False,
    )
    logger.info(p.format(name="World", age=100))
    
    p = ShotPromptTemplate(
        instruction="LLM",
        task="Hello, {{ name }}!",
        formatter="jinja2",
        strict=False,
    )
    logger.info(p.format(name="World", age=100))
