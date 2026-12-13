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
  body { font-family: 'Segoe UI', sans-serif; background: #0f1117; color: #f1f1f1; margin: 0; display: flex; flex-direction: column; height: 100vh; }
  .header { background: #181b24; padding: 14px 18px; font-weight: bold; font-size: 17px; border-bottom: 1px solid #2a2e3d; text-align: center; }
  #chat-box { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 12px; }
  .msg { padding: 11px 15px; border-radius: 12px; max-width: 85%; line-height: 1.5; white-space: pre-wrap; font-size: 15px; }
  .user { background: #2563eb; align-self: flex-end; border-bottom-right-radius: 2px; }
  .ai { background: #1e2230; align-self: flex-start; border: 1px solid #2e3448; border-bottom-left-radius: 2px; }
  .tools-bar { padding: 8px 12px; background: #141720; border-top: 1px solid #2a2e3d; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 13px; }
  select, input[type="file"] { background: #222634; color: #fff; border: 1px solid #333; padding: 5px 8px; border-radius: 6px; font-size: 13px; }
  .bar { display: flex; gap: 8px; padding: 10px; background: #181b24; border-top: 1px solid #2a2e3d; }
  .bar input[type="text"] { flex: 1; padding: 12px; border-radius: 8px; border: 1px solid #333; background: #222634; color: #fff; font-size: 15px; }
  .bar button { padding: 0 20px; border-radius: 8px; border: none; background: #2563eb; color: #fff; font-weight: bold; font-size: 15px; cursor: pointer; }
  img.edited-preview { max-width: 240px; border-radius: 8px; margin-top: 6px; display: block; border: 1px solid #444; }
  a.dl-btn { display: inline-block; margin-top: 6px; padding: 5px 10px; background: #16a34a; color: #fff; text-decoration: none; border-radius: 5px; font-size: 12px; }
</style>
</head>
<body>
<div class="header">🤖 Personal AI Assistant (PDF & Photo Solver + Editor)</div>

<div id="chat-box">
  <div class="msg ai">Namaste! Main aapka Personal AI Assistant hoon. Koi bhi PDF ya Photo upload karke uske sawal solve karwayein, ya photo ko edit karein!</div>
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
  <input type="text" id="msg-input" placeholder="Sawal likhein (ya khali chhod kar Send dabayein)..." onkeypress="if(event.key==='Enter') sendMsg()">
  <button onclick="sendMsg()" id="send-btn">Send</button>
</div>

<script>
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

  const res = await fetch("/chat", { method: "POST", body: fd });
  const data = await res.json();

  let aiHtml = `<div class="msg ai">${data.reply}`;
  if (data.edited_image) {
    aiHtml += `<img class="edited-preview" src="data:image/png;base64,${data.edited_image}">`;
    aiHtml += `<a class="dl-btn" href="data:image/png;base64,${data.edited_image}" download="edited_photo.png">⬇️ Edited Photo Download Karein</a>`;
  }
  aiHtml += `</div>`;

  box.innerHTML += aiHtml;
  box.scrollTop = box.scrollHeight;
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

        # 1. Agar PDF hai toh text nikalein
        if file.filename.lower().endswith(".pdf") or mime_type == "application/pdf":
            reader = PdfReader(io.BytesIO(file_bytes))
            for page in reader.pages:
                pdf_text += page.extract_text() or ""

        # 2. Agar Photo hai aur Edit Mode chuna gaya hai toh photo edit karein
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
