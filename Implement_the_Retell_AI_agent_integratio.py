```python
# File: voice_ai_assistant/services/retell_ai_service.py

import os
import httpx
from typing import Optional
from pydantic import BaseModel
from fastapi import HTTPException

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

class RetellAIConfig(BaseModel):
    api_key: str
    base_url: str
    voice_id: str

class RetellAIService:
    def __init__(self):
        self.config = RetellAIConfig(
            api_key=os.getenv("RETELL_AI_API_KEY"),
            base_url=os.getenv("RETELL_AI_BASE_URL"),
            voice_id=os.getenv("ELEVENLABS_VOICE_ID")
        )
        if not all([self.config.api_key, self.config.base_url, self.config.voice_id]):
            raise ValueError("Missing required Retell AI configuration")

    async def create_call_session(self, phone_number: str) -> str:
        url = f"{self.config.base_url}/calls"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "phone_number": phone_number,
            "voice_id": self.config.voice_id
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, headers=headers)
            if response.status_code != 201:
                raise HTTPException(status_code=response.status_code, detail="Failed to create call session")
            return response.json().get("session_id")

    async def end_call_session(self, session_id: str) -> None:
        url = f"{self.config.base_url}/calls/{session_id}"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}"
        }

        async with httpx.AsyncClient() as client:
            response = await client.delete(url, headers=headers)
            if response.status_code != 204:
                raise HTTPException(status_code=response.status_code, detail="Failed to end call session")

    async def get_call_status(self, session_id: str) -> Optional[str]:
        url = f"{self.config.base_url}/calls/{session_id}/status"
        headers = {
            "Authorization": f"Bearer {self.config.api_key}"
        }

        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=headers)
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="Failed to retrieve call status")
            return response.json().get("status")
```

This code defines a `RetellAIService` class that interacts with the Retell AI API. It includes methods for creating, ending, and checking the status of call sessions. The service uses environment variables for configuration and handles errors explicitly using `HTTPException`.