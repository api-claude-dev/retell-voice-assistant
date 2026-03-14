```bash
# Initialize a new GitHub repository named retell-voice-assistant
git init retell-voice-assistant
cd retell-voice-assistant

# Create a .gitignore file for Python projects
echo "__pycache__/\n*.py[cod]\n*.env\n*.sqlite3\n*.log\n*.egg-info/\n*.DS_Store" > .gitignore

# Create the necessary project structure
mkdir app
touch app/main.py app/api.py app/models.py app/utils.py app/config.py
touch requirements.txt Dockerfile docker-compose.yml .dockerignore README.md

# Create a sample requirements.txt
echo "fastapi\nuvicorn\nhttpx" > requirements.txt

# Create a sample Dockerfile
cat <<EOL > Dockerfile
# File: Dockerfile

# Use the official Python image from the Docker Hub
FROM python:3.10-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Create and set the working directory
RUN mkdir /app
WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code
COPY ./app /app

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
EOL

# Create a sample docker-compose.yml
cat <<EOL > docker-compose.yml
version: '3.8'

services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - ENV_VAR_NAME=value
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
EOL

# Create a .dockerignore file
echo "venv/\n__pycache__/\n*.pyc\n*.pyo\n*.pyd\n*.db\n*.sqlite3\n*.env" > .dockerignore

# Create a sample README.md
cat <<EOL > README.md
# Retell Voice Assistant

## Project Overview
Retell Voice Assistant is a FastAPI application that integrates voice capabilities using Twilio and ElevenLabs.

## Architecture Diagram
```
[User] --> [FastAPI] --> [Twilio] --> [Voice API]
```

## Prerequisites
- Python 3.10
- Docker
- Docker Compose

## Setup Instructions
1. Clone the repository.
2. Run `docker-compose up --build` to start the application.

## Environment Variables
- `ENV_VAR_NAME`: Description of the environment variable.

## API Endpoints
- `GET /health`: Check the health of the application.

## Twilio Configuration
Follow the Twilio documentation to set up your account and obtain credentials.

## Retell AI Agent Setup Guide
Instructions for setting up the Retell AI agent.

## ElevenLabs Voice Integration Steps
Instructions for integrating ElevenLabs voice capabilities.

## Deployment Instructions
Instructions for deploying the application.

## Troubleshooting
Common issues and their solutions.
EOL

# Create a GitHub Actions CI workflow for running tests on push
mkdir -p .github/workflows
cat <<EOL > .github/workflows/ci.yml
name: CI

on:
  push:
    branches:
      - main

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v2

      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'

      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt

      - name: Run tests
        run: |
          # Add your test command here
          echo "No tests defined yet."
EOL

# Initialize git and commit the files
git add .
git commit -m "Initial commit with project structure and configuration"

# Create a new GitHub repository and push the code
# Note: Replace <YOUR_GITHUB_USERNAME> with your actual GitHub username
gh repo create retell-voice-assistant --public --source=. --remote=origin
git push -u origin main
```
