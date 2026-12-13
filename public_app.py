import io
import base64
from fastapi import FastAPI, Form, UploadFile, File
from fastapi.responses import HTMLResponse
from pypdf import PdfReader
from PIL import Image, ImageEnhance, ImageFilter

import ai_engine

app = FastAPI()

HTML_UI = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Personal AI Assistant</title>
<style>
  * { box-sizing: border-box; }
  body {
    font-family: 'Segoe UI', system-ui, sans-serif;
    background: #0b0e14;
    color: #f1f5f9;
    margin: 0;
    display: flex;
    flex-direction: column;
    height: 100vh;
  }

  /* Header with Custom Glowing Logo */
  .header {
    background: #131824;
    padding: 12px 18px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-bottom: 1px solid #222b3c;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
  }
  .logo-orb {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    background: conic-gradient(from 0deg, #3b82f6, #8b5cf6, #ec4899, #06b6d4, #3b82f6);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 0 14px rgba(59, 130, 246, 0.6);
    animation: spinSlow 8s linear infinite;
  }
  .logo-inner {
    width: 26px;
    height: 26px;
    border-radius: 50%;
    background: #0b0e14;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: bold;
    font-size: 13px;
    color: #60a5fa;
  }
  @keyframes spinSlow {
    100% { transform: rotate(360deg); }
  }
  .brand-title {
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0.3px;
  }
  .tts-toggle {
    background: #1e293b;
    border: 1px solid #334155;
    color: #e2e8f0;
    padding: 6px 12px;
    border-radius: 20px;
    font-size: 13px;
    cursor: pointer;
  }
  .tts-toggle.active {
    background: #1d4ed8;
    border-color: #3b82f6;
  }

  /* Chat Area */
  #chat-box {
    flex: 1;
    overflow-y: auto;
    padding: 16px;
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .msg {
    padding: 12px 16px;
    border-radius: 14px;
    max-width: 84%;
    line-height: 1.55;
    white-space: pre-wrap;
    font-size: 15px;
  }
  .user {
    background: linear-gradient(135deg, #2563eb, #1d4ed8);
    align-self: flex-end;
    border-bottom-right-radius: 3px;
  }
  .ai {
    background: #161d2b;
    align-self: flex-start;
    border: 1px solid #263147;
    border-bottom-left-radius: 3px;
  }
  img.preview-img {
    max-width: 240px;
    border-radius: 10px;
    margin-top: 8px;
    display: block;
    border: 1px solid #334155;
  }
  a.dl-btn {
    display: inline-block;
    margin-top: 8px;
    padding: 6px 12px;
    background: #16a34a;
    color: #fff;
    text-decoration: none;
    border-radius: 6px;
    font-size: 13px;
    font-weight: 600;
  }

  /* Gol Voice Orb Overlay (Bolte waqt gol ghumne wala animation + live text) */
  #voice-overlay {
    display: none;
    position: fixed;
    inset: 0;
    background: rgba(11, 14, 20, 0.92);
    backdrop-filter: blur(8px);
    z-index: 999;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    padding: 24px;
    text-align: center;
  }
  .gol-circle {
    width: 130px;
    height: 130px;
    border-radius: 50%;
    background: radial-gradient(circle, #38bdf8, #3b82f6, #8b5cf6);
    box-shadow: 0 0 35px #3b82f6, 0 0 70px rgba(139, 92, 246, 0.7);
    animation: pulseOrb 1.2s ease-in-out infinite;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 42px;
    margin-bottom: 24px;
  }
  @keyframes pulseOrb {
    0%, 100% { transform: scale(1); box-shadow: 0 0 30px #3b82f6; }
    50% { transform: scale(1.16); box-shadow: 0 0 60px #ec4899, 0 0 90px #3b82f6; }
  }
  #live-transcript {
    font-size: 20px;
    font-weight: 500;
    color: #f8fafc;
    max-width: 520px;
    min-height: 60px;
    background: #161d2b;
    padding: 14px 20px;
    border-radius: 12px;
    border: 1px solid #334155;
    margin-bottom: 20px;
  }
  .stop-voice-btn {
    background: #ef4444;
    color: white;
    border: none;
    padding: 10px 24px;
    border-radius: 25px;
    font-size: 15px;
    font-weight: bold;
    cursor: pointer;
  }

  /* Tools & Input Bar */
  .tools-bar {
    padding: 8px 14px;
    background: #111622;
    border-top: 1px solid #222b3c;
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    align-items: center;
    font-size: 13px;
  }
  select, input[type="file"] {
    background: #1e2638;
    color: #f1f5f9;
    border: 1px solid #334155;
    padding: 5px 8px;
    border-radius: 6px;
    font-size: 13px;
  }
  .bar {
    display: flex;
    gap: 8px;
    padding: 10px 14px;
    background: #131824;
    border-top: 1px solid #222b3c;
    align-items: center;
  }
  .mic-btn {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    border: none;
    background: linear-gradient(135deg, #ec4899, #8b5cf6);
    color: #fff;
    font-size: 19px;
    cursor: pointer;
    flex-shrink: 0;
  }
  .bar input[type="text"] {
    flex: 1;
    padding: 12px 14px;
    border-radius: 22px;
    border: 1px solid #334155;
    background: #1e2638;
    color: #fff;
    font-size: 15px;
    outline: none;
  }
  .send-btn {
    padding: 12px 20px;
    border-radius: 22px;
    border: none;
    background: #2563eb;
    color: #fff;
    font-weight: bold;
    font-size: 15px;
    cursor: pointer;
  }
</style>
</head>
<body>

<div class="header">
  <div class="brand">
    <div class="logo-orb"><div class="logo-inner">AI</div></div>
    <span class="brand-title">Personal AI Assistant</span>
  </div>
  <button id="tts-btn" class="tts-toggle active" onclick="toggleTTS()">🔊 Auto Speak: ON</button>
</div>

<div id="chat-box">
  <div class="msg ai">Namaste! Main aapka Personal AI Assistant hoon. Aap bolkar, likhkar, ya koi bhi PDF / Photo upload karke sawal solve karwa sakte hain aur photo edit bhi kar sakte hain!</div>
</div>

<!-- Gol Voice Animation + Live Speech-to-Text Overlay -->
<div id="voice-overlay">
  <div class="gol-circle">🎙️</div>
  <div style="color:#94a3b8; font-size:14px; margin-bottom:8px;">Boliye, main sun raha hoon...</div>
  <div id="live-transcript">Aapki awaaz yahan likhi jayegi...</div>
  <button class="stop-voice-btn" onclick="stopVoice()">Band Karein (Cancel)</button>
</div>

<div class="tools-bar">
  <label>📎 PDF / Photo: <input type="file" id="upload-file" accept=".pdf,image/*"></label>
  <label>🎨 Photo Edit:
    <select id="edit-mode">
      <option value="none">No Edit (Sirf Solve Karein)</option>
      <option value="enhance">Auto HD / Bright</option>
      <option value="bw">Black & White (Scan Look)</option>
      <option value="sharpen">Sharpen Text</option>
      <option value="rotate">Rotate 90°</option>
    </select>
  </label>
</div>

<div class="bar">
  <button class="mic-btn" onclick="startVoice()" title="Bolkar Puchhein">🎤</button>
  <input type="text" id="msg-input" placeholder="Sawal likhein ya mic dabakar bolein..." onkeypress="if(event.key==='Enter') sendMsg()">
  <button class="send-btn" onclick="sendMsg()" id="send-btn">Send</button>
</div>

<script>
let autoSpeak = true;
let recognition = null;

function toggleTTS() {
  autoSpeak = !autoSpeak;
  const btn = document.getElementById("tts-btn");
  btn.innerText = autoSpeak ? "🔊 Auto Speak: ON" : "🔇 Auto Speak: OFF";
  btn.classList.toggle("active", autoSpeak);
  if (!autoSpeak) window.speechSynthesis.cancel();
}

function speakText(text) {
  if (!autoSpeak || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const cleanText = text.replace(/[*#_`]/g, '');
  const utter = new SpeechSynthesisUtterance(cleanText);
  utter.lang = 'hi-IN';
  window.speechSynthesis.speak(utter);
}

// Live Speech-to-Text with Gol Circle
function startVoice() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    alert("Aapke browser mein voice recognition support nahi hai. Chrome ka upyog karein.");
    return;
  }

  const overlay = document.getElementById("voice-overlay");
  const transcriptBox = document.getElementById("live-transcript");
  const inputBox = document.getElementById("msg-input");

  overlay.style.display = "flex";
  transcriptBox.innerText = "Sun raha hoon...";

  recognition = new SpeechRecognition();
  recognition.lang = 'hi-IN';
  recognition.interimResults = true;
  recognition.continuous = false;

  let finalTranscript = "";

  recognition.onresult = (event) => {
    let interim = "";
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const text = event.results[i][0].transcript;
      if (event.results[i].isFinal) {
        finalTranscript += text;
      } else {
        interim += text;
      }
    }
    const currentText = (finalTranscript + interim).trim();
    if (currentText) {
      transcriptBox.innerText = currentText;
      inputBox.value = currentText;
    }
  };

  recognition.onend = () => {
    overlay.style.display = "none";
    if (inputBox.value.trim()) {
      sendMsg();
    }
  };

  recognition.onerror = () => {
    overlay.style.display = "none";
  };

  recognition.start();
}

function stopVoice() {
  if (recognition) recognition.stop();
  document.getElementById("voice-overlay").style.display = "none";
}

async function sendMsg() {
  const input = document.getElementById("msg-input");
  const fileInput = document.getElementById("upload-file");
  const editMode = document.getElementById("edit-mode").value;
  const text = input.value.trim();
  const file = fileInput.files[0];

  if (!text && !file) return;

  const box = document.getElementById("chat-box");
  let userLabel = text || (file ? `📎 Uploaded: ${file.name}` : "");
  if (file && text) userLabel = `📎 ${file.name}\n${text}`;
  box.innerHTML += `<div class="msg user">${userLabel}</div>`;

  input.value = "";
  const btn = document.getElementById("send-btn");
  btn.disabled = true; btn.innerText = "...";

  const fd = new FormData();
  fd.append("message", text);
  fd.append("edit_mode", editMode);
  if (file) fd.append("file", file);

  try {
    const res = await fetch("/chat", { method: "POST", body: fd });
    const data = await res.json();

    let aiHtml = `<div class="msg ai">${data.reply}`;
    if (data.edited_image) {
      aiHtml += `<img class="preview-img" src="data:image/png;base64,${data.edited_image}">`;
      aiHtml += `<a class="dl-btn" href="data:image/png;base64,${data.edited_image}" download="edited_photo.png">⬇️ Edited Photo Download Karein</a>`;
    }
    aiHtml += `</div>`;

    box.innerHTML += aiHtml;
    box.scrollTop = box.scrollHeight;
    speakText(data.reply);
  } catch (e) {
    box.innerHTML += `<div class="msg ai">Network error aaya hai, dubara koshish karein.</div>`;
  }

  fileInput.value = "";
  document.getElementById("edit-mode").value = "none";
  btn.disabled = false; btn.innerText = "Send";
}
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def index():
    return HTML_UI

@app.post("/chat")
async def chat(message: str = Form(""), edit_mode: str = Form("none"), file: UploadFile = File(None)):
    pdf_text = ""
    file_bytes = None
    mime_type = None
    edited_b64 = None

    if file and file.filename:
        file_bytes = await file.read()
        mime_type = file.content_type or ""

        # PDF text extract karein
        if file.filename.lower().endswith(".pdf") or mime_type == "application/pdf":
            reader = PdfReader(io.BytesIO(file_bytes))
            for page in reader.pages:
                pdf_text += page.extract_text() or ""

        # Photo Edit karein (agar edit mode chuna gaya ho)
        elif mime_type.startswith("image/") and edit_mode != "none":
            img = Image.open(io.BytesIO(file_bytes)).convert("RGB")
            if edit_mode == "enhance":
                img = ImageEnhance.Brightness(img).enhance(1.25)
                img = ImageEnhance.Contrast(img).enhance(1.3)
            elif edit_mode == "bw":
                img = img.convert("L")
            elif edit_mode == "sharpen":
                img = img.filter(ImageFilter.SHARPEN)
            elif edit_mode == "rotate":
                img = img.rotate(-90, expand=True)

            buf = io.BytesIO()
            img.save(buf, format="PNG")
            edited_b64 = base64.b64encode(buf.getvalue()).decode("utf-8")
            file_bytes = buf.getvalue()
            mime_type = "image/png"

    reply = ai_engine.ask_ai(message, file_bytes=file_bytes, mime_type=mime_type, pdf_text=pdf_text)
    return {"reply": reply, "edited_image": edited_b64}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
