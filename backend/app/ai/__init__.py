"""Everything about the AI model, split by job:

    client.py      calls OpenRouter (NVIDIA Nemotron) and reads the JSON answer
    prompts.py     the instructions we send
    privacy.py     removes personal data before sending
    validation.py  checks the answer against our rules
    fallback.py    backup rules when the AI can't be used

services/ai_service.py connects these pieces: try AI -> check -> else backup.
"""
