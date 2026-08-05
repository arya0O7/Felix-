"""
LLM Response Validation for Hermes Trading Platform
Enforces strict Pydantic validation on all LLM outputs before execution.
"""
import json
from typing import Type, Any, Optional
from pydantic import BaseModel, ValidationError, Field
from enum import Enum

class ValidationStatus(str, Enum):
    VALID = "valid"
    INVALID = "invalid"
    LOW_CONFIDENCE = "low_confidence"

class ValidationResult(BaseModel):
    status: ValidationStatus
    data: Optional[BaseModel] = None
    errors: list[str] = Field(default_factory=list)
    confidence: float = 0.0
    raw_response: str = ""

class LLMResponseValidator:
    """
    Validates LLM responses against expected Pydantic schemas.
    
    Features:
    - Strict schema validation
    - Confidence scoring
    - Error collection and reporting
    - Safe fallback mode
    """
    
    def __init__(self, min_confidence: float = 0.7):
        self.min_confidence = min_confidence
    
    def validate(
        self, 
        response: str, 
        model_class: Type[BaseModel],
        context: Optional[dict] = None
    ) -> ValidationResult:
        """
        Validate LLM response against a Pydantic model.
        
        Args:
            response: Raw LLM output (JSON string or dict)
            model_class: Expected Pydantic model class
            context: Optional context for confidence scoring
            
        Returns:
            ValidationResult with status, validated data, and errors
        """
        try:
            # Parse JSON if string
            if isinstance(response, str):
                try:
                    data = json.loads(response)
                except json.JSONDecodeError as e:
                    return ValidationResult(
                        status=ValidationStatus.INVALID,
                        errors=[f"Invalid JSON: {str(e)}"],
                        raw_response=response
                    )
            else:
                data = response
            
            # Validate against Pydantic model
            validated = model_class.model_validate(data)
            
            # Calculate confidence score
            confidence = self._calculate_confidence(validated, context)
            
            if confidence < self.min_confidence:
                return ValidationResult(
                    status=ValidationStatus.LOW_CONFIDENCE,
                    data=validated,
                    confidence=confidence,
                    errors=[f"Confidence {confidence:.2f} below threshold {self.min_confidence}"],
                    raw_response=response
                )
            
            return ValidationResult(
                status=ValidationStatus.VALID,
                data=validated,
                confidence=confidence,
                raw_response=response
            )
            
        except ValidationError as e:
            errors = [f"{err['loc']}: {err['msg']}" for err in e.errors()]
            return ValidationResult(
                status=ValidationStatus.INVALID,
                errors=errors,
                raw_response=response
            )
        except Exception as e:
            return ValidationResult(
                status=ValidationStatus.INVALID,
                errors=[f"Unexpected error: {str(e)}"],
                raw_response=response
            )
    
    def _calculate_confidence(
        self, 
        validated: BaseModel, 
        context: Optional[dict] = None
    ) -> float:
        """
        Calculate confidence score based on validation results.
        
        Default implementation returns 1.0 for valid models.
        Override in subclasses for domain-specific scoring.
        """
        # Check for confidence field if present
        if hasattr(validated, 'confidence'):
            conf_value = getattr(validated, 'confidence')
            if isinstance(conf_value, (int, float)):
                return min(1.0, max(0.0, conf_value / 100.0))
        
        # Check for certainty/score fields
        for field_name in ['certainty', 'score', 'probability']:
            if hasattr(validated, field_name):
                value = getattr(validated, field_name)
                if isinstance(value, (int, float)):
                    return min(1.0, max(0.0, value / 100.0))
        
        return 1.0  # Full confidence for valid schema

# Example usage schemas
class TradeDecision(BaseModel):
    action: str  # "buy", "sell", "hold"
    symbol: str
    confidence: float
    reasoning: str
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    
    class Config:
        json_schema_extra = {
            "example": {
                "action": "buy",
                "symbol": "XAUUSD",
                "confidence": 85.0,
                "reasoning": "Bullish divergence on RSI",
                "stop_loss": 1950.0,
                "take_profit": 2050.0
            }
        }

class RiskAssessment(BaseModel):
    risk_level: str  # "low", "medium", "high", "critical"
    exposure: float
    var_95: Optional[float] = None
    max_drawdown: Optional[float] = None
    recommendations: list[str] = Field(default_factory=list)

# Global validator instance
llm_validator = LLMResponseValidator(min_confidence=0.7)

def validate_llm_response(
    response: str, 
    model_class: Type[BaseModel],
    context: Optional[dict] = None
) -> ValidationResult:
    """Convenience function for validating LLM responses."""
    return llm_validator.validate(response, model_class, context)

def validate_or_raise(
    response: str, 
    model_class: Type[BaseModel],
    context: Optional[dict] = None
) -> BaseModel:
    """
    Validate LLM response and raise exception if invalid.
    
    Returns validated model or raises ValueError.
    """
    result = llm_validator.validate(response, model_class, context)
    
    if result.status == ValidationStatus.INVALID:
        raise ValueError(f"LLM response validation failed: {', '.join(result.errors)}")
    
    if result.status == ValidationStatus.LOW_CONFIDENCE:
        raise ValueError(f"LLM response confidence too low: {result.confidence:.2f}")
    
    return result.data
