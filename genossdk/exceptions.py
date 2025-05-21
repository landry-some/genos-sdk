

class BaseLLMException(Exception):
    """Base exception for all LLM exceptions"""
    
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)
        
    def __str__(self) -> str:
        return f"{self.__class__.__name__}(code={self.code}, message={self.message})"
