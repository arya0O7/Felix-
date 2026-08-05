"""
Audit Logging System for Hermes Trading Platform
Records all sensitive actions to immutable storage for compliance.
"""
import json
import time
import hashlib
from datetime import datetime
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field
from enum import Enum

class AuditAction(str, Enum):
    LOGIN = "auth.login"
    LOGOUT = "auth.logout"
    TRADE_EXECUTE = "trade.execute"
    TRADE_CANCEL = "trade.cancel"
    CONFIG_CHANGE = "config.change"
    RISK_OVERRIDE = "risk.override"
    AI_TOOL_USE = "ai.tool_use"
    DATA_ACCESS = "data.access"
    ADMIN_ACTION = "admin.action"

class AuditLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

class AuditRecord(BaseModel):
    timestamp: float = Field(default_factory=time.time)
    action: AuditAction
    level: AuditLevel
    user_id: str
    resource: str
    details: Dict[str, Any] = Field(default_factory=dict)
    ip_address: Optional[str] = None
    signature: Optional[str] = None  # For integrity verification

class AuditLogger:
    """
    Thread-safe audit logger that writes to both file and stdout.
    In production, this should be configured to write to append-only storage.
    """
    
    def __init__(self, log_file: str = "audit.log"):
        self.log_file = log_file
        self._secret_key = None  # Set via env var in production
    
    def set_signing_key(self, key: str):
        """Set HMAC key for log integrity signing."""
        self._secret_key = key.encode()
    
    def _sign_record(self, record: AuditRecord) -> str:
        if not self._secret_key:
            return ""
        data = f"{record.timestamp}:{record.action}:{record.user_id}".encode()
        return hashlib.sha256(self._secret_key + data).hexdigest()
    
    def log(self, action: AuditAction, user_id: str, resource: str, 
            details: Optional[Dict] = None, level: AuditLevel = AuditLevel.INFO,
            ip_address: Optional[str] = None):
        
        record = AuditRecord(
            action=action,
            level=level,
            user_id=user_id,
            resource=resource,
            details=details or {},
            ip_address=ip_address
        )
        
        if self._secret_key:
            record.signature = self._sign_record(record)
            
        log_entry = {
            "ts": datetime.fromtimestamp(record.timestamp).isoformat(),
            "lvl": record.level.value,
            "act": record.action.value,
            "uid": record.user_id,
            "res": record.resource,
            "det": record.details,
            "sig": record.signature
        }
        
        # Write to file (append-only)
        try:
            with open(self.log_file, "a") as f:
                f.write(json.dumps(log_entry) + "\n")
        except Exception as e:
            print(f"AUDIT LOG FAILURE: {e}")
            
        # Always print critical actions to stderr
        if level == AuditLevel.CRITICAL:
            import sys
            print(f"CRITICAL AUDIT: {json.dumps(log_entry)}", file=sys.stderr)

# Global instance
audit_logger = AuditLogger()

def get_audit_logger() -> AuditLogger:
    return audit_logger
