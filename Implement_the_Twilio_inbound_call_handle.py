```python
# File: voice_ai_assistant/routers/inbound_call.py

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from twilio.twiml.voice_response import VoiceResponse, Gather
import os
import httpx
from pydantic import BaseModel

router = APIRouter()

# Define environment variables
RETELL_API_URL = os.getenv("RETELL_API_URL")
RETELL_API_KEY = os.getenv("RETELL_API_KEY")

class CallInput(BaseModel):
    From: str
    To: str
    CallSid: str

@router.post("/inbound-call")
async def inbound_call_handler(request: Request):
    try:
        form_data = await request.form()
        call_input = CallInput(**form_data)

        # Create a TwiML response
        response = VoiceResponse()

        # Gather input from the caller
        gather = Gather(num_digits=1, action="/process-keypress", method="POST")
        gather.say("Please press 1 to connect to an agent.")
        response.append(gather)

        # If no input is received, reject the call
        response.reject(reason="busy")

        return PlainTextResponse(str(response), media_type="application/xml")
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

@router.post("/process-keypress")
async def process_keypress(request: Request):
    try:
        form_data = await request.form()
        digits = form_data.get("Digits")

        # Check if the input is valid
        if digits != "1":
            response = VoiceResponse()
            response.say("Invalid input. Goodbye.")
            response.hangup()
            return PlainTextResponse(str(response), media_type="application/xml")

        # Forward the call to Retell AI agent
        async with httpx.AsyncClient() as client:
            retell_response = await client.post(
                RETELL_API_URL,
                headers={"Authorization": f"Bearer {RETELL_API_KEY}"},
                json={"call_sid": form_data.get("CallSid")}
            )

        if retell_response.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to connect to Retell AI")

        response = VoiceResponse()
        response.say("Connecting you to an agent.")
        return PlainTextResponse(str(response), media_type="application/xml")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")
```

```python
# File: voice_ai_assistant/main.py

from fastapi import FastAPI
from routers import inbound_call

def create_app() -> FastAPI:
    app = FastAPI()
    app.include_router(inbound_call.router)
    return app

app = create_app()
```

```bash
# Ensure you have the necessary dependencies in your requirements.txt or pyproject.toml
pip install fastapi uvicorn twilio httpx python-dotenv pydantic
```

```env
# .env file
RETELL_API_URL=https://api.retell.ai/call
RETELL_API_KEY=your_retell_api_key
```