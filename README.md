# Retell Voice AI Assistant

**Production-ready Voice AI Phone Assistant** built with **Retell AI Agent API**, **ElevenLabs custom voice**, and **Twilio telephony**.

This project demonstrates how to build a **real-time conversational phone agent** capable of answering inbound calls, transferring calls, detecting voicemail automatically, and filtering spam using Twilio DTMF keypress detection.

The assistant runs on **Python + FastAPI** and integrates with **Retell’s voice agent infrastructure** to enable natural phone conversations powered by modern AI speech models.

---

# Features

### AI Voice Phone Agent

* Real-time AI voice conversations
* Custom **ElevenLabs voice**
* Built using **Retell AI Agent API**

### Inbound Call Handling

* Accept incoming phone calls via **Twilio**
* Connect calls directly to the AI agent

### Smart Call Transfers

* Transfer calls to human agents
* Route calls to specific numbers
* Trigger transfers based on conversation context

### Voicemail Detection

* Uses **Retell `call_ended` webhook**
* Automatically detects voicemail vs real conversation
* Enables automation workflows after call completion

### Spam / Robocall Filter

* Uses **Twilio `Gather` verb**
* Requires caller keypress verification
* Prevents bot and robocall spam

### Production Architecture

* FastAPI backend
* Webhook-based event handling
* Telephony infrastructure ready

---

# Architecture

```
Caller
  │
  ▼
Twilio Phone Number
  │
  ▼
FastAPI Server
  │
  ├── Twilio Webhooks
  ├── Retell AI Agent API
  │
  ▼
Retell AI Voice Agent
  │
  ▼
ElevenLabs Voice
```

Call flow:

1. Caller dials Twilio number
2. Twilio forwards call to FastAPI webhook
3. Twilio `Gather` filters spam via keypress
4. Call connects to Retell AI agent
5. AI conducts conversation
6. Optional transfer to human agent
7. Retell sends `call_ended` webhook for post-processing

---

# Tech Stack

**Backend**

* Python
* FastAPI
* Retell AI Agent API

**Voice & Telephony**

* Twilio Voice API
* ElevenLabs custom voice

**Infrastructure**

* Webhooks
* REST APIs
* Async FastAPI endpoints

Voice assistants combine speech recognition, LLM reasoning, and speech synthesis to enable natural conversations over phone or voice channels. ([arXiv][1])

---

# Project Structure

```
retell-voice-assistant/

app/
 ├── main.py
 ├── routes/
 │   ├── twilio_webhook.py
 │   ├── retell_webhook.py
 │
 ├── services/
 │   ├── retell_service.py
 │   ├── twilio_service.py
 │
 ├── utils/
 │   ├── voicemail_detection.py
 │   └── spam_filter.py

.env.example
requirements.txt
README.md
```

---

# Installation

### 1 Clone repo

```bash
git clone https://github.com/api-claude-dev/retell-voice-assistant.git

cd retell-voice-assistant
```

---

### 2 Create virtual environment

```bash
python -m venv venv
source venv/bin/activate
```

---

### 3 Install dependencies

```bash
pip install -r requirements.txt
```

---

### 4 Configure environment variables

Create `.env`

```
RETELL_API_KEY=
RETELL_AGENT_ID=

TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=

ELEVENLABS_API_KEY=

BASE_WEBHOOK_URL=
```

---

# Running the Server

```bash
uvicorn app.main:app --reload --port 8000
```

Server runs at:

```
http://localhost:8000
```

---

# Twilio Setup

1. Buy a **Twilio phone number**
2. Set webhook URL

```
https://your-domain.com/inbound-call
```

3. Configure voice webhook in Twilio console

---

# Retell Setup

1. Create a **Retell AI agent**
2. Configure the voice (ElevenLabs)
3. Set webhook

```
https://your-domain.com/retell-webhook
```

---

# Example Call Flow

```
Caller: "Hi I need help with my order"

AI Agent:
"Sure, I can help with that. Can you provide your order number?"

Caller provides details.

AI:
"I'll transfer you to a support specialist."

Call transfers to human agent.
```

---

# API Endpoints

### Twilio inbound call

```
POST /inbound-call
```

Handles incoming calls and starts AI conversation.

---

### Retell webhook

```
POST /retell-webhook
```

Handles events such as:

* `call_ended`
* `voicemail_detected`
* `conversation_summary`

---

# Security Considerations

Production deployment should include:

* Webhook signature validation
* Rate limiting
* Twilio request validation
* Logging & monitoring

---

# Deployment

Recommended deployment platforms:

* Railway
* Fly.io
* AWS
* Render
* DigitalOcean

Expose server with:

```
HTTPS endpoint
```

Use **ngrok** for local testing.

---

# Example Use Cases

* AI receptionist
* customer support automation
* appointment booking agent
* lead qualification agent
* outbound sales assistant

---

# Roadmap

Future improvements:

* Conversation memory
* CRM integration
* call analytics dashboard
* vector memory for calls
* autonomous AI agents

---

# Contributing

Pull requests are welcome.

If you'd like to improve the project:

* fork the repo
* create a feature branch
* submit a PR


