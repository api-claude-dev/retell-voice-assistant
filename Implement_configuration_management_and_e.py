```python
# File: voice_ai_assistant/config/settings.py

from pydantic import BaseSettings, Field, validator
import os

class Settings(BaseSettings):
    retell_api_key: str = Field(..., env='RETELL_API_KEY')
    elevenlabs_voice_id: str = Field(..., env='ELEVENLABS_VOICE_ID')
    twilio_account_sid: str = Field(..., env='TWILIO_ACCOUNT_SID')
    twilio_auth_token: str = Field(..., env='TWILIO_AUTH_TOKEN')
    twilio_phone_number: str = Field(..., env='TWILIO_PHONE_NUMBER')
    retell_webhook_secret: str = Field(..., env='RETELL_WEBHOOK_SECRET')
    transfer_number: str = Field(..., env='TRANSFER_NUMBER')

    @validator('retell_api_key', 'elevenlabs_voice_id', 'twilio_account_sid', 
               'twilio_auth_token', 'twilio_phone_number', 'retell_webhook_secret', 
               'transfer_number')
    def check_non_empty(cls, v):
        if not v:
            raise ValueError('Field cannot be empty')
        return v

# Load settings from environment variables
settings = Settings()

# Create a .env.example file if it doesn't exist
def create_env_example():
    env_example_content = f"""
RETELL_API_KEY=
ELEVENLABS_VOICE_ID=
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
RETELL_WEBHOOK_SECRET=
TRANSFER_NUMBER=
"""
    if not os.path.exists('.env.example'):
        with open('.env.example', 'w') as f:
            f.write(env_example_content.strip())

create_env_example()
```