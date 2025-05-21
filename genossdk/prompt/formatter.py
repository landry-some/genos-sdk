from abc import ABC, abstractmethod
from string import Formatter
from typing import Any, Mapping, Sequence


class PromptFormatter(ABC):
    """Base class for prompt formatters."""

    @property
    @abstractmethod
    def is_strict(self) -> bool:
        """Whether the formatter is strict or not."""
        pass


class FStringPromptFormatter(PromptFormatter, Formatter):
    def __init__(self, strict: bool = True) -> None:
        """Initialize the formatter."""
        super().__init__()
        self._strict = strict

    def check_unused_args(
        self,
        used_args: Sequence[int | str],
        args: Sequence,
        kwargs: Mapping[str, Any],
    ) -> None:
        """Check to see if extra parameters are passed."""
        extra = set(kwargs).difference(used_args)
        if extra and self.is_strict:
            raise KeyError(extra)

    def vformat(
        self, format_string: str, args: Sequence, kwargs: Mapping[str, Any]
    ) -> str:
        """Check that no arguments are provided."""
        if len(args) > 0:
            raise ValueError(
                "No arguments should be provided, "
                "everything should be passed as keyword arguments."
            )
        return super().vformat(format_string, args, kwargs)

    @property
    def is_strict(self) -> bool:
        return self._strict

    def __call__(self, template: str, **kwargs: Mapping[str, Any]) -> str:
        """Format a template using f-string syntax."""
        return self.format(template, **kwargs)


class Jinja2PromptFormatter(PromptFormatter):
    def __init__(self, strict: bool = True) -> None:
        """Initialize the formatter."""
        self._strict = strict

    def __call__(self, template: str, **kwargs: Mapping[str, Any]) -> str:
        """Format a template using jinja2."""
        try:
            from jinja2 import Template
        except ImportError:
            raise ImportError(
                "jinja2 not installed, which is needed to use the jinja2_formatter. "
                "Please install it with `pip install jinja2`."
            )

        if self.is_strict:
            self.check_unused_args(template, **kwargs)

        return Template(template).render(**kwargs)

    def check_unused_args(self, template: str, **kwargs: Mapping[str, Any]) -> None:
        from jinja2 import Environment, meta

        env = Environment()
        template = env.parse(template)
        used_args = meta.find_undeclared_variables(template)
        extra = set(kwargs).difference(used_args)
        if extra and self.is_strict:
            raise KeyError(extra)

    @property
    def is_strict(self) -> bool:
        return self._strict
