from app.llm.azure_openai import AzureOpenAILLMService
from app.llm.base import BaseLLMService


def get_llm_service() -> BaseLLMService:
    return AzureOpenAILLMService()
