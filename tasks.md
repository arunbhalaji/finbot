# FinBot — Build Tasks

## Ordered Task List for Antigravity

---

**Task 1 — Project Setup & Dependencies**
Create the project folder with `main.py`, `requirements.txt` (fastapi, uvicorn, google-generativeai, python-dotenv, python-multipart), `.env.example`, and copy `code.html` into the root. Do not modify `code.html` layout or styles at this stage.

**Task 2 — Environment Configuration**
Create a `.env` file with `GEMINI_API_KEY=` as a placeholder. In `main.py`, use `python-dotenv` to load the key at startup; if the key is missing or empty, raise a `RuntimeError` with a clear message so the student knows immediately what to fix.

**Task 3 — FastAPI App + Static File Serving**
Initialize the FastAPI app in `main.py`. Serve `code.html` as a `FileResponse` at the `GET /` route so the UI loads at `http://localhost:8000`. Add uvicorn startup in a `if __name__ == "__main__"` block on port 8000.

**Task 4 — Gemini Client & System Instruction**
Initialize the `google-generativeai` client with the API key and instantiate `gemini-2.5-flash-lite` with the fintech system instruction: the bot answers fintech questions helpfully with disclaimers only where genuinely needed, and refuses only fraud assistance, harmful instructions, or off-topic asks.

**Task 5 — `/chat` POST Endpoint**
Build the `/chat` endpoint accepting `{ "message": str, "history": list }`. Reconstruct the conversation history, call `model.generate_content()` or `chat.send_message()`, extract the reply text, and return `{ "reply": str }`.

**Task 6 — Error Handling (429, 403, and General Exceptions)**
Wrap all Gemini API calls in error handling that treats each case distinctly: HTTP 429 / `ResourceExhausted` triggers one retry after a 2-second sleep, then returns a friendly "FinBot is busy, try again in a moment" message if still failing; HTTP 403 / `PermissionDenied` / any `GoogleAPIError` returns the actual error string in the chat (e.g., "API key invalid or has no permissions") so students can debug bad keys — do NOT return the generic busy message for these; all other exceptions are logged and return "Something went wrong, please retry."

**Task 7 — `/vision` POST Endpoint**
Build the `/vision` endpoint accepting a multipart form with `file: UploadFile` and optional `message: str`. Read the image bytes, encode to base64, build the Gemini multimodal content payload, and send it to the model. Apply the same error handling from Task 6. Return `{ "reply": str }`.

**Task 8 — Remove All Demo/Placeholder Data from `code.html`**
Scan `code.html` for any hardcoded bot messages, sample replies, fake conversation history, or demo chat bubbles in the HTML structure or inline scripts. Remove all of them so the chat area starts empty and shows only real Gemini responses.

**Task 9 — Add `marked.js` and Wire Markdown Rendering**
Add `<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>` to `code.html` before the chat script. All bot message bubbles must render content via `marked.parse(text)` set as `innerHTML` — never as `textContent`. This is non-negotiable: Gemini outputs `**bold**` and `*italic*` natively and they must display as formatted HTML.

**Task 10 — Empty-Send Guard**
Attach an `input` event listener to the text field in `code.html`. When the trimmed value is empty, set `sendBtn.disabled = true` and apply `opacity-30 cursor-not-allowed` classes. When non-empty, re-enable the button. Also prevent form submission on Enter when the field is empty. The send button must already be disabled on page load (it is in the Stitch HTML — preserve this).

**Task 11 — Wire Chat Input to `/chat` Endpoint**
Add the `sendMessage()` function to `code.html`: on Send click or Enter keypress, read the input, append a user bubble, push to the local `history` array, POST to `/chat` with message and history, show a typing indicator while waiting, then append the bot's reply bubble using `marked.parse()`. Scroll the chat area to the latest message after each append.

**Task 12 — Wire Suggestion Chips**
Attach click listeners to the three example-question chips in the empty state (`How does UPI work?`, `Is UPI safe?`, `What is a payment gateway?`). On click, populate the text input with the chip's text, fire the `input` event to enable the send button, hide the empty state, and call `sendMessage()`.

**Task 13 — Wire Image Upload to `/vision` Endpoint**
Attach a click listener to the image-upload icon button that triggers a hidden `<input type="file" accept="image/*">`. On file selection, POST the image and any current text input to `/vision` as multipart form data, show a typing indicator, then render the bot's reply as a Markdown bubble. Clear the file input after each upload.

**Task 14 — End-to-End Test & Verification Checklist**
Run the app with `uvicorn main:app --reload --port 8000` and verify: (a) UI loads at `/`, (b) send button is disabled on load and enables only with text, (c) a fintech question returns a real Gemini response with Markdown rendered correctly, (d) a 429 scenario returns the friendly retry message and not the key error, (e) an invalid API key returns the actual permission error string in the chat, (f) an off-topic image upload returns the fintech redirect message, (g) suggestion chips auto-send correctly, (h) no demo or placeholder text appears anywhere in the chat.
