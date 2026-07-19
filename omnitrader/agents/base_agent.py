"""
OmniTrader Base Agent — Abstract agent interface for all AI specialists.

Inspired by:
  - TradingAgents' LangChain-based agent creation pattern
  - Kronos' unified financial prompt layer
  - Hermes Agent's persistent learning loop
  - OpenAlice's research → signal → manage → exit lifecycle
"""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from omnitrader.core.config import config
from omnitrader.core.exceptions import AgentExecutionError, AgentTimeoutError, LLMProviderError
from omnitrader.core.logging import create_correlation_id, get_logger
from omnitrader.core.types import AgentRole, Direction, MarketRegime, PortfolioRating
from omnitrader.schemas.models import AgentOutput, MarketSnapshot

log = get_logger(__name__, component="agent")


# ---------------------------------------------------------------------------
# LLM Client (multi-provider, inspired by TradingAgents' factory)
# ---------------------------------------------------------------------------

def _call_llm(
    prompt: str,
    system_prompt: str = "",
    model: Optional[str] = None,
    temperature: float = 0.1,
    max_tokens: int = 2048,
) -> str:
    """
    Multi-provider LLM caller — supports OpenAI, Anthropic, Google, and Ollama.
    Pattern adapted from TradingAgents' llm_clients/ factory system.
    """
    provider = config.llm_provider
    model = model or config.llm_model

    if provider == "openai":
        return _call_openai(prompt, system_prompt, model, temperature, max_tokens)
    elif provider == "anthropic":
        return _call_anthropic(prompt, system_prompt, model, temperature, max_tokens)
    elif provider == "google":
        return _call_google(prompt, system_prompt, model, temperature, max_tokens)
    elif provider == "ollama":
        return _call_ollama(prompt, system_prompt, model, temperature, max_tokens)
    else:
        raise LLMProviderError(f"Unknown LLM provider: {provider}")


def _call_openai(prompt, system_prompt, model, temperature, max_tokens):
    try:
        from openai import OpenAI
        client = OpenAI(
            api_key=config.openai_api_key,
            base_url=config.openai_base_url if config.openai_base_url else None
        )
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content
    except Exception as e:
        raise LLMProviderError(f"OpenAI call failed: {e}")


def _call_anthropic(prompt, system_prompt, model, temperature, max_tokens):
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=config.anthropic_api_key)
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system_prompt or "You are a financial analyst.",
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
        )
        return response.content[0].text
    except Exception as e:
        raise LLMProviderError(f"Anthropic call failed: {e}")


def _call_google(prompt, system_prompt, model, temperature, max_tokens):
    try:
        import google.generativeai as genai
        genai.configure(api_key=config.google_api_key)
        gen_model = genai.GenerativeModel(model)
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        response = gen_model.generate_content(full_prompt)
        return response.text
    except Exception as e:
        raise LLMProviderError(f"Google AI call failed: {e}")


def _call_ollama(prompt, system_prompt, model, temperature, max_tokens):
    try:
        import requests
        url = f"{config.ollama_base_url}/api/generate"
        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        response = requests.post(url, json={
            "model": model,
            "prompt": full_prompt,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }, timeout=config.llm_timeout_seconds)
        return response.json().get("response", "")
    except Exception as e:
        raise LLMProviderError(f"Ollama call failed: {e}")


# ---------------------------------------------------------------------------
# Base Agent
# ---------------------------------------------------------------------------

class BaseAgent(ABC):
    """
    Abstract base agent — every specialist (Technical, Fundamental,
    Sentiment, Risk, Bull/Bear) extends this class.

    Lifecycle inspired by OpenAlice: analyze → synthesize → recommend.
    """

    def __init__(self, role: AgentRole, weight: float = 1.0):
        self.role = role
        self.weight = weight  # Influence weight in the decision engine
        self._logger = get_logger(f"agent.{role.value.lower()}", component=role.value)

    @abstractmethod
    def build_prompt(self, snapshot: MarketSnapshot, indicators: Dict[str, Any], **kwargs) -> str:
        """Build the analysis prompt from market data and indicators."""
        ...

    @property
    def system_prompt(self) -> str:
        """Default system prompt — override in subclasses for specialization."""
        return (
            "You are a professional financial analyst specializing in "
            f"{self.role.value.lower().replace('_', ' ')} analysis. "
            "Provide specific, actionable insights with supporting evidence. "
            "End with a clear recommendation: BUY, SELL, or HOLD with a confidence "
            "score from 0.0 to 1.0."
        )

    def analyze(
        self,
        snapshot: MarketSnapshot,
        indicators: Dict[str, Any],
        correlation_id: str = "",
        **kwargs,
    ) -> AgentOutput:
        """
        Execute the agent's analysis pipeline:
          1. Build prompt from data
          2. Call LLM
          3. Parse response into structured AgentOutput
        """
        correlation_id = correlation_id or create_correlation_id()
        start_time = time.time()

        self._logger.info(
            f"Starting analysis for {snapshot.ticker}",
            extra={"ticker": snapshot.ticker, "correlation_id": correlation_id},
        )

        try:
            prompt = self.build_prompt(snapshot, indicators, **kwargs)
            response = _call_llm(
                prompt=prompt,
                system_prompt=self.system_prompt,
                temperature=config.llm_temperature,
            )

            output = self._parse_response(response, snapshot, correlation_id)

            duration_ms = int((time.time() - start_time) * 1000)
            self._logger.info(
                f"Analysis complete: {output.direction.value} @ {output.confidence:.2f}",
                extra={
                    "ticker": snapshot.ticker,
                    "duration_ms": duration_ms,
                    "confidence": output.confidence,
                    "action": output.direction.value,
                    "correlation_id": correlation_id,
                },
            )
            return output

        except LLMProviderError as e:
            self._logger.error(f"LLM call failed: {e}", extra={"ticker": snapshot.ticker})
            # Return a neutral fallback
            return AgentOutput(
                agent_role=self.role,
                ticker=snapshot.ticker,
                direction=Direction.HOLD,
                confidence=0.0,
                analysis=f"Agent failed: {e}",
                data_quality=0.0,
                correlation_id=correlation_id,
            )

    def _parse_response(
        self,
        response: str,
        snapshot: MarketSnapshot,
        correlation_id: str,
    ) -> AgentOutput:
        """
        Parse LLM response into AgentOutput.
        Extracts direction, confidence, and key factors from free-text.
        """
        text_lower = response.lower()

        # Extract direction
        if "strong buy" in text_lower or "strongly recommend buying" in text_lower:
            direction = Direction.BUY
        elif "buy" in text_lower and "don't buy" not in text_lower:
            direction = Direction.BUY
        elif "strong sell" in text_lower or "strongly recommend selling" in text_lower:
            direction = Direction.SELL
        elif "sell" in text_lower and "don't sell" not in text_lower:
            direction = Direction.SELL
        else:
            direction = Direction.HOLD

        # Extract confidence
        confidence = 0.5
        import re
        conf_match = re.search(r"confidence[:\s]*([0-9]*\.?[0-9]+)", text_lower)
        if conf_match:
            try:
                confidence = min(1.0, max(0.0, float(conf_match.group(1))))
            except ValueError:
                pass

        # Extract key factors (lines starting with - or *)
        key_factors = []
        for line in response.split("\n"):
            stripped = line.strip()
            if stripped.startswith(("- ", "* ", "• ")):
                key_factors.append(stripped[2:].strip())

        return AgentOutput(
            agent_role=self.role,
            ticker=snapshot.ticker,
            direction=direction,
            confidence=confidence,
            rating=self._direction_to_rating(direction, confidence),
            analysis=response,
            key_factors=key_factors[:10],
            data_quality=1.0,
            correlation_id=correlation_id,
        )

    @staticmethod
    def _direction_to_rating(direction: Direction, confidence: float) -> PortfolioRating:
        """Map direction + confidence to 5-tier portfolio rating (TradingAgents pattern)."""
        if direction == Direction.BUY:
            return PortfolioRating.BUY if confidence >= 0.7 else PortfolioRating.OVERWEIGHT
        elif direction == Direction.SELL:
            return PortfolioRating.SELL if confidence >= 0.7 else PortfolioRating.UNDERWEIGHT
        else:
            return PortfolioRating.HOLD
