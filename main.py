import os
import asyncio
import base64
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
import uvicorn
import google.generativeai as genai
import google.api_core.exceptions as gapi
from dotenv import load_dotenv
import logging

# Configure basic logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Verify API Key
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is not set in the environment or .env file.")

# Initialize FastAPI App
app = FastAPI(title="FinBot API")

# Initialize Gemini Client
genai.configure(api_key=GEMINI_API_KEY)

# System Instruction
SYSTEM_INSTRUCTION = """You are FinBot, a specialized assistant for financial technology topics including UPI, digital payments, payment gateways, neobanking, KYC, blockchain in fintech, embedded finance, and merchant services.

Answer fintech questions clearly, practically, and helpfully. Add brief disclaimers only when genuinely needed (e.g., "check with your bank for account-specific issues"). Do not add disclaimers to routine informational questions.

Refuse only: requests that assist fraud, scams, or hacking; off-topic questions unrelated to fintech; harmful or illegal instructions. For off-topic questions, say: "I'm specialized in financial technology. Could you ask something related to payments, fintech apps, or digital banking?"

For image inputs, first assess whether the image is fintech-related (payment app UI, QR code, bank statement, transaction record, KYC screen, POS machine, blockchain explorer). If not fintech-related, respond: "This image doesn't appear to be fintech-related. I'm specialized in financial technology — try uploading something like a payment app screen, QR code, or transaction record."
"""

# Instantiate Model
# We're using gemini-2.5-flash-lite as specified
model = genai.GenerativeModel(
    model_name="gemini-2.5-flash-lite",
    system_instruction=SYSTEM_INSTRUCTION
)

# Root Endpoint: Serve the static code.html
@app.get("/")
async def get_index():
    return FileResponse("code.html")

# Helper for wrapping Gemini calls with retry and error mapping
async def call_gemini_with_retry(fn):
    try:
        # We need to run the potentially synchronous generativeai methods in a thread pool
        # if they aren't natively async. Currently google-generativeai supports async generation via generate_content_async
        return await fn()
    except gapi.ResourceExhausted:
        await asyncio.sleep(2)
        try:
            return await fn()
        except gapi.ResourceExhausted:
            raise HTTPException(status_code=503, detail="FinBot is a little busy right now — please try again in a moment.")
    except gapi.PermissionDenied as e:
        raise HTTPException(status_code=403, detail=f"API key error: {str(e)}")
    except gapi.GoogleAPIError as e:
        raise HTTPException(status_code=502, detail=f"Google API error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Something went wrong. Please retry.")


@app.post("/chat")
async def chat_endpoint(request: Request):
    data = await request.json()
    message = data.get("message", "")
    history_data = data.get("history", [])

    if not message:
        raise HTTPException(status_code=400, detail="Message is required")

    # Reconstruct history into format accepted by the SDK
    # History must be a list of dicts with 'role' ('user' or 'model') and 'parts'
    formatted_history = []
    for turn in history_data:
        formatted_history.append({
            "role": "model" if turn.get("role") == "bot" else turn.get("role"),
            "parts": turn.get("parts")
        })

    async def generate():
        chat_session = model.start_chat(history=formatted_history)
        response = await chat_session.send_message_async(message)
        return response.text

    reply = await call_gemini_with_retry(generate)
    return {"reply": reply}


@app.post("/vision")
async def vision_endpoint(file: UploadFile = File(...), message: str = Form(default="What can you tell me about this image?")):
    # Read the file bytes
    file_bytes = await file.read()
    
    # We can pass the raw bytes directly to Gemini, or base64 encode them.
    # The gemini API accepts dicts for inline data:
    image_part = {
        "mime_type": file.content_type,
        "data": file_bytes
    }
    
    contents = [message, image_part]

    async def generate():
        response = await model.generate_content_async(contents)
        return response.text

    reply = await call_gemini_with_retry(generate)
    return {"reply": reply}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
