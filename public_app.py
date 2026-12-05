import os
import io
import secrets
from fastapi import FastAPI, Form, UploadFile, File, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from dotenv import load_dotenv
from pypdf import PdfReader

import database
import ai_engine

load_dotenv()
app = FastAPI()

# Session token -> username mapping
SESSIONS = {}
DAILY_LIMIT = 20  # Har user ek din mein kitne sawal puch sakta hai

HTML_UI = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Personal AI Assistant</title>
<style>
  body { font-family: 'Segoe UI', sans-serif; background: #0f1117; color: #f1f1f1; margin: 0; display: flex; flex-direction: column; height: 100vh; }
  .header { background: #181b24; padding: 14px 18px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #2a2e3d; }
  .header span { font-weight: bold; font-size: 17px; }
  .card { max-width: 400px; margin: auto; padding: 24px; background: #181b24; border-radius: 12px; width: 88%; border: 1px solid #2a2e3d; }
  input { width: 100%; padding: 12px; margin: 8px 0; border-radius: 8px; border: 1px solid #333; background: #222634; color: #fff; box-sizing: border-box; font-size: 15px; }
  button { width: 100%; padding: 12px; margin-top: 8px; border-radius: 8px; border: none; background: #2563eb; color: #fff; font-weight: bold; font-size: 15px; cursor: pointer; }
  button.secondary { background: #2d3345; }
  #chat-box { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 12px; }
  .msg { padding: 11px 15px; border-radius: 12px; max-width: 82%; line-height: 1.5; white-space: pre-wrap; font-size: 15px; }
  .user { background: #2563eb; align-self: flex-end; border-bottom-right-radius: 2px; }
  .ai { background: #1e2230; align-self: flex-start; border: 1px solid #2e3448; border-bottom-left-radius: 2px; }
  .bar { display: flex; gap: 8px; padding: 10px; background: #181b24; border-top: 1px solid #2a2e3d; }
  .bar input[type="text"] { flex: 1; margin: 0; }
  .bar button { width: auto; margin: 0; padding: 0 20px; }
</style>
</head>
<body>
<div class="header">
  <span>🤖 AI Assistant</span>
  <button id="logout-btn" onclick="logout()" style="display:none; width:auto; margin:0; padding:6px 12px; background:#dc2626; font-size:13px;">Logout</button>
</div>

<div id="auth-box" class="card">
  <h3 id="form-title" style="margin-top:0;">Login Karein</h3>
  <input type="text" id="username" placeholder="Username">
  <input type="password" id="password" placeholder="Password">
  <button onclick="submitAuth()" id="auth-btn">Login</button>
  <button class="secondary" onclick="toggleMode()" id="toggle-btn">Naya Account Banayein (Sign Up)</button>
  <p id="auth-msg" style="color:#f87171; font-size:14px; margin-bottom:0;"></p>
</div>

<div id="chat-area" style="display:none; flex-direction:column; height:calc(100vh - 54px);">
  <div id="chat-box"></div>
  <div style="padding: 6px 12px; background:#141720; font-size:13px; color:#aaa;">
    📄 PDF Attach: <input type="file" id="pdf-file" accept=".pdf" style="width:auto; padding:2px; margin:0; border:none;">
  </div>
  <div class="bar">
    <input type="text" id="msg-input" placeholder="Apna sawal likhein..." onkeypress="if(event.key==='Enter') sendMsg()">
    <button onclick="sendMsg()" id="send-btn">Send</button>
  </div>
</div>

<script>
let isSignup = false;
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
      msgEl.style.color = "#4ade80";
      msgEl.innerText = data.message;
      toggleMode();
    } else {
      document.getElementById("auth-box").style.display = "none";
      document.getElementById("chat-area").style.display = "flex";
      document.getElementById("logout-btn").style.display = "block";
      loadHistory(data.history);
    }
  } else {
    msgEl.style.color = "#f87171";
    msgEl.innerText = data.message;
  }
}

function loadHistory(history) {
  const box = document.getElementById("chat-box");
  box.innerHTML = `<div class="msg ai">Namaste! Main aapka Personal AI Assistant hoon. Aap mujhse kuch bhi puch sakte hain ya PDF upload kar sakte hain.</div>`;
  history.forEach(item => {
    box.innerHTML += `<div class="msg ${item.role === 'user' ? 'user' : 'ai'}">${item.text}</div>`;
  });
  box.scrollTop = box.scrollHeight;
}

async function sendMsg() {
  const input = document.getElementById("msg-input");
  const text = input.value.trim();
  if (!text) return;
  const box = document.getElementById("chat-box");
  box.innerHTML += `<div class="msg user">${text}</div>`;
  input.value = "";
  const btn = document.getElementById("send-btn");
  btn.disabled = true; btn.innerText = "...";

  const fd = new FormData();
  fd.append("message", text);
  const pdf = document.getElementById("pdf-file").files[0];
  if (pdf) fd.append("pdf", pdf);

  const res = await fetch("/chat", { method: "POST", body: fd });
  const data = await res.json();
  box.innerHTML += `<div class="msg ai">${data.reply}</div>`;
  box.scrollTop = box.scrollHeight;
  document.getElementById("pdf-file").value = "";
  btn.disabled = false; btn.innerText = "Send";
}

async function logout() {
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
    reply = ai_engine.ask_ai(username, message, pdf_text, pdf_name)
    database.save_message(username, "assistant", reply)
    return {"reply": reply}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)