# FinBot — Implementation Plan

## Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI (Python) |
| AI Model | `gemini-2.5-flash-lite` via `google-generativeai` Python SDK |
| Frontend | Vanilla JS — `code.html` used as-is, no redesign |
| Markdown Rendering | `marked.js` via CDN |
| Config | `python-dotenv` — `GEMINI_API_KEY` loaded from `.env` |
| Server | Uvicorn, port 8000 |

---

## Project Structure

```
finbot/
├── main.py              # FastAPI app — all backend logic
├── .env                 # GEMINI_API_KEY=your_key_here (never committed)
├── .env.example         # Template: GEMINI_API_KEY=
├── requirements.txt     # Dependencies
└── code.html            # UI from Google Stitch (served at /)
```

---

## Components — Build Order

### 1. Environment & Dependencies
Set up the project folder. Create `requirements.txt`:
```
fastapi
uvicorn
google-generativeai
python-dotenv
python-multipart
```
Create `.env` and `.env.example`. Load `GEMINI_API_KEY` via `python-dotenv` at app startup. Fail fast with a clear error if the key is missing.

### 2. FastAPI App Skeleton (`main.py`)
Initialize FastAPI. Mount `code.html` as a static file served at `/` using `FileResponse`. Add CORS middleware if needed for local development.

### 3. Gemini Client Initialization
Configure `google.generativeai` with the API key. Instantiate `gemini-2.5-flash-lite` model with the fintech system instruction (see §5). Use `start_chat()` for session-aware conversation OR reconstruct history from the request payload per call.

### 4. `/chat` POST Endpoint
- Accepts: `{ "message": str, "history": [ {role, parts} ] }`
- Rebuilds conversation history from the payload and calls `model.generate_content()` or `chat.send_message()`
- Extracts text from `response.content` blocks
- Returns: `{ "reply": str }`
- Error handling: see §6

### 5. System Instruction
```
You are FinBot, a specialized assistant for financial technology topics including UPI, digital payments, payment gateways, neobanking, KYC, blockchain in fintech, embedded finance, and merchant services.

Answer fintech questions clearly, practically, and helpfully. Add brief disclaimers only when genuinely needed (e.g., "check with your bank for account-specific issues"). Do not add disclaimers to routine informational questions.

Refuse only: requests that assist fraud, scams, or hacking; off-topic questions unrelated to fintech; harmful or illegal instructions. For off-topic questions, say: "I'm specialized in financial technology. Could you ask something related to payments, fintech apps, or digital banking?"

For image inputs, first assess whether the image is fintech-related (payment app UI, QR code, bank statement, transaction record, KYC screen, POS machine, blockchain explorer). If not fintech-related, respond: "This image doesn't appear to be fintech-related. I'm specialized in financial technology — try uploading something like a payment app screen, QR code, or transaction record."
```

### 6. Error Handling in `/chat` and `/vision`
```python
import asyncio
import google.api_core.exceptions as gapi

async def call_gemini_with_retry(fn):
    try:
        return await fn()
    except gapi.ResourceExhausted:          # 429
        await asyncio.sleep(2)
        try:
            return await fn()
        except gapi.ResourceExhausted:
            raise HTTPException(503, "FinBot is a little busy right now — please try again in a moment.")
    except gapi.PermissionDenied as e:      # 403
        raise HTTPException(403, f"API key error: {str(e)}")
    except gapi.GoogleAPIError as e:        # Other Google API errors
        raise HTTPException(502, f"Google API error: {str(e)}")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(500, "Something went wrong. Please retry.")
```

### 7. `/vision` POST Endpoint
- Accepts: multipart form — `file: UploadFile`, `message: str` (optional)
- Reads file bytes, encodes to base64, constructs `{"type": "image", "source": {...}}` content block
- Sends to Gemini with the system instruction active
- Returns: `{ "reply": str }`
- Same error handling as `/chat`

### 8. Frontend Wiring in `code.html`
Modify `code.html` in-place (do not change layout/styles):

**Remove:**
- Any hardcoded demo messages, sample bot replies, or fake conversation history in the HTML or inline `<script>` blocks

**Add via `<script>` at bottom of `<body>`:**

```javascript
// marked.js for Markdown rendering
// <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>

const input = document.querySelector('input[type="text"]');
const sendBtn = document.querySelector('button[disabled]');  // send button
const chatArea = document.querySelector('main');
const uploadBtn = document.querySelector('button .add_photo_alternate')?.closest('button');
const fileInput = document.createElement('input');
fileInput.type = 'file'; fileInput.accept = 'image/*';

let history = [];

// Empty-send guard
input.addEventListener('input', () => {
  const hasContent = input.value.trim().length > 0;
  sendBtn.disabled = !hasContent;
  sendBtn.classList.toggle('opacity-30', !hasContent);
  sendBtn.classList.toggle('cursor-not-allowed', !hasContent);
});

// Send on button click or Enter
sendBtn.addEventListener('click', sendMessage);
input.addEventListener('keydown', e => { if (e.key === 'Enter' && !sendBtn.disabled) sendMessage(); });

async function sendMessage() {
  const text = input.value.trim();
  if (!text) return;
  appendBubble('user', text);
  history.push({ role: 'user', parts: [{ text }] });
  input.value = '';
  sendBtn.disabled = true;
  sendBtn.classList.add('opacity-30', 'cursor-not-allowed');
  hideEmptyState();

  const typingId = showTyping();
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, history })
    });
    const data = await res.json();
    const reply = res.ok ? data.reply : data.detail;
    removeTyping(typingId);
    appendBubble('bot', reply);
    history.push({ role: 'model', parts: [{ text: reply }] });
  } catch (err) {
    removeTyping(typingId);
    appendBubble('bot', 'Something went wrong. Please retry.');
  }
}

function appendBubble(role, markdown) {
  const html = marked.parse(markdown);
  const wrapper = document.createElement('div');
  wrapper.className = role === 'user'
    ? 'flex justify-end mb-2'
    : 'flex justify-start mb-2';
  wrapper.innerHTML = role === 'user'
    ? `<div class="bg-primary text-on-primary rounded-2xl rounded-br-sm px-4 py-3 max-w-[80%] text-body-md">${html}</div>`
    : `<div class="bg-surface-container text-on-surface rounded-2xl rounded-bl-sm px-4 py-3 max-w-[80%] text-body-md prose">${html}</div>`;
  chatArea.appendChild(wrapper);
  wrapper.scrollIntoView({ behavior: 'smooth', block: 'end' });
}
```

### 9. Suggestion Chip Wiring
Each of the three example-question chips in the empty state should populate the input field and trigger `sendMessage()` on click:
```javascript
document.querySelectorAll('main button').forEach(btn => {
  btn.addEventListener('click', () => {
    input.value = btn.querySelector('span:first-child').textContent;
    input.dispatchEvent(new Event('input'));
    sendMessage();
  });
});
```

### 10. Image Upload Wiring
```javascript
uploadBtn.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', async () => {
  const file = fileInput.files[0];
  if (!file) return;
  const formData = new FormData();
  formData.append('file', file);
  formData.append('message', input.value.trim() || 'What can you tell me about this image?');
  hideEmptyState();
  const typingId = showTyping();
  try {
    const res = await fetch('/vision', { method: 'POST', body: formData });
    const data = await res.json();
    removeTyping(typingId);
    appendBubble('bot', res.ok ? data.reply : data.detail);
  } catch {
    removeTyping(typingId);
    appendBubble('bot', 'Something went wrong uploading the image. Please retry.');
  }
  fileInput.value = '';
});
```

---

## Markdown Rendering — Critical Note

Gemini natively outputs Markdown. Without a renderer, responses will display raw `**bold**` and `*italic*` symbols in the chat. `marked.js` must be loaded via CDN before any chat script runs:

```html
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
```

All bot bubble content must be set via `marked.parse(text)` — never via `.textContent`.

---

## API Reference

- Gemini SDK docs: https://ai.google.dev/gemini-api/docs
- Model: `gemini-2.5-flash-lite`
- Free tier limits: 15 RPM, 1000 RPD, 1M token context window, multimodal supported
