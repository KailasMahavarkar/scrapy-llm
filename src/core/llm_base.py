"""
Base LLM service for making calls to different providers via OpenRouter.

All LLM access is unified through OpenRouter API for simplicity and consistency.
"""
from typing import Optional, Dict, Any
import logging
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from src.config.settings import settings

logger = logging.getLogger(__name__)


class LLMService:
    """Base service for LLM operations via OpenRouter."""
    
    def __init__(self):
        if not settings.openrouter_api_key:
            raise ValueError(
                "OpenRouter API key is required. "
                "Please set OPENROUTER_API_KEY in your .env file. "
                "Get your key at: https://openrouter.ai/keys"
            )
    
    def _get_llm(
        self, 
        provider_key: str, 
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> ChatOpenAI:
        """
        Get LLM instance for a specific provider via OpenRouter.
        
        Args:
            provider_key: Key from settings.llm_providers (e.g., "google", "anthropic")
            temperature: Override default temperature
            max_tokens: Override default max_tokens
        
        Returns:
            ChatOpenAI instance configured for OpenRouter
        """
        model_name = settings.llm_providers.get(provider_key)
        if not model_name:
            raise ValueError(f"Unknown provider key: {provider_key}")
        
        temp = temperature if temperature is not None else settings.default_temperature
        max_tok = max_tokens if max_tokens is not None else settings.max_tokens
        
        logger.info(f"Creating LLM for {provider_key}: {model_name}")
        
        # All models accessed through OpenRouter
        return ChatOpenAI(
            model=model_name,
            temperature=temp,
            max_tokens=max_tok,
            openai_api_key=settings.openrouter_api_key,
            openai_api_base="https://openrouter.ai/api/v1",
            default_headers={
                "HTTP-Referer": settings.frontend_url,
                "X-Title": "LeetCode Visualizer"
            }
        )
    
    async def call_llm(
        self,
        provider_key: str,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> tuple[str, Dict[str, Any]]:
        """
        Call LLM with prompts and return response.
        
        Args:
            provider_key: Key from settings.llm_providers
            system_prompt: System prompt
            user_prompt: User prompt
            temperature: Override default temperature
            max_tokens: Override default max_tokens
        
        Returns:
            Tuple of (response_text, metadata)
        """
        try:
            llm = self._get_llm(provider_key, temperature, max_tokens)
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            logger.info(f"Calling LLM {provider_key}...")
            response = await llm.ainvoke(messages)
            
            content = response.content
            
            # Extract metadata
            metadata = {
                "provider": provider_key,
                "model": settings.llm_providers.get(provider_key),
                "temperature": temperature or settings.default_temperature,
            }
            
            # Add token usage if available
            if hasattr(response, 'response_metadata'):
                metadata.update(response.response_metadata)
            
            logger.info(f"LLM {provider_key} responded with {len(content)} characters")
            
            return content, metadata
        
        except Exception as e:
            logger.error(f"Error calling LLM {provider_key}: {e}")
            raise
    
    async def call_llm_streaming(
        self,
        provider_key: str,
        system_prompt: str,
        user_prompt: str,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ):
        """
        Call LLM with streaming response.
        
        Args:
            provider_key: Key from settings.llm_providers
            system_prompt: System prompt
            user_prompt: User prompt
            temperature: Override default temperature
            max_tokens: Override default max_tokens
        
        Yields:
            Response chunks
        """
        try:
            llm = self._get_llm(provider_key, temperature, max_tokens)
            
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt)
            ]
            
            logger.info(f"Calling LLM {provider_key} with streaming...")
            
            async for chunk in llm.astream(messages):
                if hasattr(chunk, 'content'):
                    yield chunk.content
        
        except Exception as e:
            logger.error(f"Error streaming from LLM {provider_key}: {e}")
            raise

