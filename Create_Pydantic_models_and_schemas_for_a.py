```python
# File: voice_ai_assistant/models/schemas.py

from pydantic import BaseModel, Field, validator, HttpUrl
from typing import Optional, List
from datetime import datetime

# Twilio Webhook Payload Model
class TwilioWebhookPayload(BaseModel):
    CallSid: str
    AccountSid: str
    From: str
    To: str
    CallStatus: str
    ApiVersion: str
    Direction: str
    ForwardedFrom: Optional[str]
    CallerName: Optional[str]

    @validator('CallSid', 'AccountSid', 'From', 'To', 'CallStatus', 'ApiVersion', 'Direction')
    def not_empty(cls, v):
        if not v:
            raise ValueError('Field cannot be empty')
        return v

# Retell Webhook Payload Model
class RetellWebhookPayload(BaseModel):
    call_id: str
    event_type: str
    duration: int
    voicemail_detected: bool
    metadata: Optional[dict]

    @validator('call_id', 'event_type')
    def not_empty(cls, v):
        if not v:
            raise ValueError('Field cannot be empty')
        return v

# Call Transfer Request Model
class CallTransferRequest(BaseModel):
    call_sid: str
    target_number: str
    transfer_mode: str = Field(..., regex='^(warm|cold)$')

    @validator('call_sid', 'target_number')
    def not_empty(cls, v):
        if not v:
            raise ValueError('Field cannot be empty')
        return v

# Call Transfer Response Model
class CallTransferResponse(BaseModel):
    success: bool
    message: str
    error_code: Optional[int]

# Voicemail Detection Result Model
class VoicemailDetectionResult(BaseModel):
    call_id: str
    voicemail_detected: bool
    duration: int
    follow_up_action: Optional[str]

    @validator('call_id')
    def not_empty(cls, v):
        if not v:
            raise ValueError('Field cannot be empty')
        return v

# API Response Envelope Model
class ApiResponseEnvelope(BaseModel):
    status: str
    data: Optional[dict]
    errors: Optional[List[str]]

    @validator('status')
    def valid_status(cls, v):
        if v not in ['success', 'failure']:
            raise ValueError('Status must be either "success" or "failure"')
        return v
```

This code defines Pydantic models for various request and response types used in the application, ensuring proper validation and error handling.