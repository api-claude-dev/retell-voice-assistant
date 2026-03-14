```python
# File: voice_ai_assistant/routers/webhook.py

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
import logging

router = APIRouter()

# Initialize logger
logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

@router.post("/webhook/call-ended")
async def call_ended_webhook(request: Request):
    try:
        # Parse the incoming JSON payload
        payload = await request.json()
        
        # Extract necessary fields from the payload
        call_id = payload.get("call_id")
        call_duration = payload.get("call_duration")
        voicemail_detected = payload.get("voicemail_detected", False)
        
        # Log the received call end event
        logger.info(f"Call ended: ID={call_id}, Duration={call_duration}, Voicemail Detected={voicemail_detected}")
        
        # Determine if the call was a voicemail based on metadata or duration
        if voicemail_detected or (call_duration and call_duration < 30):  # Assuming <30 seconds might indicate voicemail
            # Trigger follow-up actions for voicemail
            logger.info(f"Voicemail detected for call ID={call_id}. Initiating follow-up actions.")
            # Example: send_voicemail_notification(call_id)
            # Example: schedule_callback(call_id)
        else:
            # Handle normal call completion
            logger.info(f"Normal call completion for call ID={call_id}. No further action required.")
        
        return JSONResponse(content={"status": "success"}, status_code=200)
    
    except Exception as e:
        logger.error(f"Error processing call-ended webhook: {str(e)}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
```

This code sets up a FastAPI router to handle POST requests to the `/webhook/call-ended` endpoint. It processes the incoming JSON payload to determine if a call ended in voicemail and logs the outcome, triggering follow-up actions as necessary.