# FinBot — Product Requirements Document

## Vision

FinBot is a mobile-first AI chatbot specialized in financial technology — covering UPI, digital payments, payment gateways, neobanking, KYC, blockchain in fintech, and embedded finance. It gives users clear, practical, trustworthy answers without unnecessary jargon or paranoid refusals. The bot is a knowledgeable fintech friend, not a liability-averse disclaimer machine.

---

## Target User

- Students learning about fintech, UPI, and digital payments
- Small business owners exploring merchant payment options
- Developers building payment integrations
- General users curious about how apps like Google Pay or PhonePe work
- Fintech enthusiasts and early-career professionals

---

## Must-Have Features

### 1. Fintech-Specialized Chat
- Answers questions across the full fintech domain: UPI, wallets, payment gateways, KYC, neobanking, blockchain, fraud prevention, merchant onboarding
- Uses `gemini-2.5-flash-lite` via the Google Generative AI Python SDK
- Maintains conversational context within a session (full message history sent per request)
- Renders Gemini's Markdown output (bold, italics, lists) as proper HTML using `marked.js`

### 2. System Instruction Behavior
- The bot MUST be helpful and informative. It should answer general fintech questions directly and confidently.
- Add disclaimers only when genuinely appropriate (e.g., "consult your bank for account-specific issues").
- **Refuse only:** requests for fraud/scam assistance, hacking payment systems, off-topic asks (entertainment, medical, unrelated general knowledge), or harmful instructions.
- Do NOT refuse routine informational questions. "How does UPI work?" must get a full answer, not a hedge.

### 3. Image Upload with Topic Verification
- Users can upload an image via the image-upload button in the input bar
- The image is sent to a `/vision` POST endpoint along with optional text
- Gemini evaluates whether the image is fintech-related (payment app screenshots, QR codes, bank statements, transaction records, KYC screens, POS machines, etc.)
- If the image is off-topic (food, selfies, nature, medical), the bot responds with a polite redirect: "This image doesn't appear to be fintech-related. Try uploading a payment screen, QR code, or transaction record."

### 4. Empty Message Guard
- The Send button is visually disabled (reduced opacity, `cursor-not-allowed`, `disabled` attribute) when the input field is empty or contains only whitespace
- Enabled only when there is valid non-whitespace content

### 5. Error Handling
- **HTTP 429 (rate limit):** Retry once after a 2-second delay. If still failing, show: "FinBot is a little busy right now — please try again in a moment."
- **HTTP 403 / PermissionDenied / GoogleAPIError:** Show the actual error message in the chat (e.g., "API key is invalid or has no permissions for this project"). Must NOT be swallowed as a generic busy message — this is critical for student debugging.
- **Other exceptions:** Log server-side, show: "Something went wrong. Please retry."

### 6. UI Fidelity
- Use `code.html` (exported from Google Stitch) as-is — no redesign
- All demo data, placeholder messages, and fake conversation history must be removed
- Chat must show only real Gemini responses

---

## Non-Goals

- No user authentication or accounts
- No persistent chat history across sessions (in-memory only)
- No real financial transactions or payment processing
- No support for languages other than English (v1)
- No native mobile app (web only)
- No admin dashboard or analytics

---

## Success Criteria

| Metric | Target |
|---|---|
| Fintech questions answered helpfully | ≥ 95% of domain queries get a real answer |
| Empty send blocked | 100% — no blank messages reach the backend |
| Markdown renders correctly | Bold, italics, and lists display as HTML, not raw symbols |
| Rate limit handled gracefully | Retry logic works; user sees friendly message, not a crash |
| API key errors surfaced distinctly | 403/PermissionDenied shows actual error, not generic busy message |
| Off-topic images rejected | Bot redirects politely without hallucinating fintech context |
| Page load to first response | < 3 seconds on a standard mobile connection |
