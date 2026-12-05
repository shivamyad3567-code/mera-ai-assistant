import os
import io
import time
import secrets
from fastapi import FastAPI, Form, UploadFile, File, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from dotenv import load_dotenv
from pypdf import PdfReader

import database
import ai_engine

load_dotenv()
app = FastAPI()

SESSIONS = {}
DAILY_LIMIT = 20

HTML_UI = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Personal AI Assistant</title>
<style>
  body { font-family: 'Segoe UI', sans-serif; background: #131314; color: #e3e3e3; margin: 0; display: flex; flex-direction: column; height: 100vh; }
  .header { background: #131314; padding: 12px 16px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #282a2c; }
  .header span { font-weight: 600; font-size: 18px; color: #e3e3e3; }
  .header-btns { display: flex; gap: 8px; align-items: center; }
  .card { max-width: 400px; margin: auto; padding: 24px; background: #1e1f20; border-radius: 16px; width: 88%; border: 1px solid #333537; }
  .card input { width: 100%; padding: 12px; margin: 8px 0; border-radius: 10px; border: 1px solid #3c4043; background: #131314; color: #fff; box-sizing: border-box; font-size: 15px; }
  .card button { width: 100%; padding: 12px; margin-top: 8px; border-radius: 24px; border: none; background: #8ab4f8; color: #131314; font-weight: bold; font-size: 15px; cursor: pointer; }
  .card button.secondary { background: #2d2f31; color: #e3e3e3; }
  #chat-box { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 14px; }
  .msg { padding: 12px 16px; border-radius: 18px; max-width: 82%; line-height: 1.5; white-space: pre-wrap; font-size: 15px; }
  .user { background: #282a2c; color: #e3e3e3; align-self: flex-end; border-bottom-right-radius: 4px; }
  .ai { background: transparent; color: #e3e3e3; align-self: flex-start; padding-left: 4px; }

  /* Gemini Pill Bar Style */
  .bottom-wrap { padding: 8px 12px 14px 12px; background: #131314; display: flex; flex-direction: column; align-items: center; }
  #file-badge { display: none; background: #282a2c; color: #8ab4f8; font-size: 12px; padding: 4px 12px; border-radius: 12px; margin-bottom: 6px; align-items: center; gap: 8px; }
  .gemini-bar { width: 100%; max-width: 760px; background: #1e1f20; border: 1px solid #3c4043; border-radius: 32px; display: flex; align-items: center; padding: 6px 10px; box-sizing: border-box; gap: 6px; }
  .gemini-bar:focus-within { background: #282a2c; border-color: #5f6368; }
  .icon-btn { background: transparent; border: none; color: #c4c7c5; width: 38px; height: 38px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 20px; cursor: pointer; flex-shrink: 0; padding: 0; }
  .icon-btn:hover { background: #333537; color: #fff; }
  .gemini-bar input[type="text"] { flex: 1; background: transparent; border: none; outline: none; color: #e3e3e3; font-size: 16px; padding: 8px 4px; min-width: 0; }
  .gemini-bar input[type="text"]::placeholder { color: #9aa0a6; }
  #mic-btn.listening { background: #ea4335; color: #fff; animation: pulse 1s infinite; }
  #send-btn { background: #8ab4f8; color: #131314; font-size: 16px; font-weight: bold; }
  #send-btn:disabled { background: #3c4043; color: #888; }
  .disclaimer { font-size: 11px; color: #8e918f; margin-top: 6px; text-align: center; }
  @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
</style>
</head>
<body>
<div class="header">
  <span>✨ AI Assistant</span>
  <div class="header-btns">
    <button id="voice-toggle" onclick="toggleVoice()" style="display:none; width:auto; margin:0; padding:6px 12px; border-radius:20px; border:none; background:#1e1f20; color:#e3e3e3; font-size:13px; cursor:pointer;">🔊 ON</button>
    <button id="logout-btn" onclick="logout()" style="display:none; width:auto; margin:0; padding:6px 12px; border-radius:20px; border:none; background:#3c1e1e; color:#f28b82; font-size:13px; cursor:pointer;">Logout</button>
  </div>
</div>

<div id="auth-box" class="card">
  <h3 id="form-title" style="margin-top:0;">Login Karein</h3>
  <input type="text" id="username" placeholder="Username">
  <input type="password" id="password" placeholder="Password">
  <button onclick="submitAuth()" id="auth-btn">Login</button>
  <button class="secondary" onclick="toggleMode()" id="toggle-btn">Naya Account Banayein (Sign Up)</button>
  <p id="auth-msg" style="color:#f28b82; font-size:14px; margin-bottom:0;"></p>
</div>

<div id="chat-area" style="display:none; flex-direction:column; height:calc(100vh - 53px);">
  <div id="chat-box"></div>
  <div class="bottom-wrap">
    <div id="file-badge">
      <span id="file-name"></span>
      <span onclick="clearPdf()" style="cursor:pointer; color:#f28b82; font-weight:bold;">✕</span>
    </div>
    <input type="file" id="pdf-file" accept=".pdf" style="display:none;" onchange="onPdfSelected()">
    <div class="gemini-bar">
      <button class="icon-btn" onclick="document.getElementById('pdf-file').click()" title="PDF Attach Karein">＋</button>
      <input type="text" id="msg-input" placeholder="Ask Assistant..." onkeypress="if(event.key==='Enter') sendMsg()">
      <button class="icon-btn" id="mic-btn" onclick="startVoiceInput()" title="Bolkar Likhein">🎤</button>
      <button class="icon-btn" id="send-btn" onclick="sendMsg()" title="Send">➤</button>
    </div>
    <div class="disclaimer">Personal AI Assistant can make mistakes.</div>
  </div>
</div>

<script>
let isSignup = false;
let voiceEnabled = true;

function onPdfSelected() {
  const file = document.getElementById("pdf-file").files[0];
  const badge = document.getElementById("file-badge");
  if (file) {
    document.getElementById("file-name").innerText = "📄 " + file.name;
    badge.style.display = "flex";
  } else {
    badge.style.display = "none";
  }
}

function clearPdf() {
  document.getElementById("pdf-file").value = "";
  document.getElementById("file-badge").style.display = "none";
}

function toggleVoice() {
  voiceEnabled = !voiceEnabled;
  const btn = document.getElementById("voice-toggle");
  btn.innerText = voiceEnabled ? "🔊 ON" : "🔇 OFF";
  if (!voiceEnabled && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
}

function speakText(text) {
  if (!voiceEnabled || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const cleanText = text.replace(/[*#_`]/g, '');
  const utterance = new SpeechSynthesisUtterance(cleanText);
  utterance.lang = 'hi-IN';
  utterance.rate = 1.0;
  window.speechSynthesis.speak(utterance);
}

function startVoiceInput() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    alert("Browser mic support nahi kar raha. Keyboard ke mic icon ka use karein.");
    return;
  }
  const recognition = new SpeechRecognition();
  recognition.lang = 'hi-IN';
  recognition.interimResults = false;

  const micBtn = document.getElementById("mic-btn");
  const input = document.getElementById("msg-input");

  recognition.onstart = () => {
    micBtn.classList.add("listening");
    input.placeholder = "Sun raha hoon... boliye";
  };

  recognition.onresult = (event) => {
    input.value = event.results[0][0].transcript;
  };

  recognition.onerror = (e) => {
    micBtn.classList.remove("listening");
    input.placeholder = "Ask Assistant...";
    if (e.error === 'not-allowed') {
      alert("Mic block hai! Upar address bar ke Lock/Settings icon se Microphone Allow karein.");
    }
  };

  recognition.onend = () => {
    micBtn.classList.remove("listening");
    input.placeholder = "Ask Assistant...";
  };

  recognition.start();
}

function toggleMode() {
  isSignup = !isSignup;
  document.getElementById("form-title").innerText = isSignup ? "Naya Account Banayein" : "Login Karein";
  document.getElementById("auth-btn").innerText = isSignup ? "Sign Up" : "Login";
  document.getElementById("toggle-btn").innerText = isSignup ? "Pehle se account hai? Login Karein" : "Naya Account Banayein (Sign Up)";
  document.getElementById("auth-msg").innerText = "";
}

async function submitAuth() {
  const fd = new FormData();
  fd.append("username", document.getElementById("username").value.trim());
  fd.append("password", document.getElementById("password").value);
  const url = isSignup ? "/signup" : "/login";
  const res = await fetch(url, { method: "POST", body: fd });
  const data = await res.json();
  const msgEl = document.getElementById("auth-msg");
  if (data.ok) {
    if (isSignup) {
      msgEl.style.color = "#81c995";
      msgEl.innerText = data.message;
      toggleMode();
    } else {
      document.getElementById("auth-box").style.display = "none";
      document.getElementById("chat-area").style.display = "flex";
      document.getElementById("logout-btn").style.display = "block";
      document.getElementById("voice-toggle").style.display = "block";
      loadHistory(data.history);
    }
  } else {
    msgEl.style.color = "#f28b82";
    msgEl.innerText = data.message;
  }
}

function loadHistory(history) {
  const box = document.getElementById("chat-box");
  const welcome = "Namaste! Main aapka Personal AI Assistant hoon. Aap mujhse bolkar ya likhkar kuch bhi puch sakte hain.";
  box.innerHTML = `<div class="msg ai">${welcome}</div>`;
  history.forEach(item => {
    box.innerHTML += `<div class="msg ${item.role === 'user' ? 'user' : 'ai'}">${item.text}</div>`;
  });
  box.scrollTop = box.scrollHeight;
  speakText(welcome);
}

async function sendMsg() {
  const input = document.getElementById("msg-input");
  const text = input.value.trim();
  if (!text) return;
  const box = document.getElementById("chat-box");
  box.innerHTML += `<div class="msg user">${text}</div>`;
  input.value = "";
  const btn = document.getElementById("send-btn");
  btn.disabled = true; btn.innerText = "⏳";

  const fd = new FormData();
  fd.append("message", text);
  const pdf = document.getElementById("pdf-file").files[0];
  if (pdf) fd.append("pdf", pdf);

  const res = await fetch("/chat", { method: "POST", body: fd });
  const data = await res.json();
  box.innerHTML += `<div class="msg ai">${data.reply}</div>`;
  box.scrollTop = box.scrollHeight;
  speakText(data.reply);

  clearPdf();
  btn.disabled = false; btn.innerText = "➤";
}

async function logout() {
  if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  await fetch("/logout", { method: "POST" });
  location.reload();
}
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_UI

@app.post("/signup")
def signup(username: str = Form(...), password: str = Form(...)):
    ok, msg = database.register_user(username, password)
    return {"ok": ok, "message": msg}

@app.post("/login")
def login(response: Response, username: str = Form(...), password: str = Form(...)):
    if not database.verify_user(username, password):
        return {"ok": False, "message": "Galat Username ya Password!"}
    token = secrets.token_hex(24)
    SESSIONS[token] = username.lower()
    response.set_cookie("token", token, httponly=True)
    rows = database.get_chat_history(username)
    history = [{"role": r, "text": m} for r, m in rows[-30:]]
    return {"ok": True, "history": history}

@app.post("/logout")
def logout(request: Request, response: Response):
    token = request.cookies.get("token")
    SESSIONS.pop(token, None)
    response.delete_cookie("token")
    return {"ok": True}

@app.post("/chat")
async def chat(request: Request, message: str = Form(...), pdf: UploadFile = File(None)):
    token = request.cookies.get("token")
    username = SESSIONS.get(token)
    if not username:
        return JSONResponse({"reply": "Session khatam ho gaya hai, dubara login karein."}, status_code=401)

    if database.get_today_count(username) >= DAILY_LIMIT:
        return {"reply": f"Aaj ki aapki {DAILY_LIMIT} sawalon ki limit poori ho gayi hai. Kal phir koshish karein!"}

    pdf_text, pdf_name = "", ""
    if pdf and pdf.filename:
        pdf_name = pdf.filename
        content = await pdf.read()
        reader = PdfReader(io.BytesIO(content))
        for page in reader.pages:
            pdf_text += page.extract_text() or ""

    database.save_message(username, "user", message)
    reply = ""
    for attempt in range(3):
        reply = ai_engine.ask_ai(username, message, pdf_text, pdf_name)
        if "503" not in reply and "UNAVAILABLE" not in reply:
            break
        time.sleep(2)

    database.save_message(username, "assistant", reply)
    return {"reply": reply}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
