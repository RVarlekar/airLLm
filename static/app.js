const messagesEl = document.getElementById("messages");
const welcomeEl = document.getElementById("welcome");
const form = document.getElementById("chatForm");
const input = document.getElementById("messageInput");
const sendButton = document.getElementById("sendButton");
const loadingBanner = document.getElementById("loadingBanner");
const loadingText = document.getElementById("loadingText");
const history = [];
let busy = false;
let modelReady = false;
let statusTimer = null;

function setStatus(status) {
  const dots = [document.getElementById("sideDot"), document.getElementById("topDot")];
  const sideStatus = document.getElementById("sideStatus");
  dots.forEach(dot => {
    dot.classList.remove("ready", "error");
    if (status.loaded) dot.classList.add("ready");
    else if (status.error) dot.classList.add("error");
  });
  if (status.loaded) {
    sideStatus.textContent = "Model ready";
    loadingBanner.classList.remove("visible");
    modelReady = true;
  } else if (status.loading) {
    sideStatus.textContent = "Loading model";
    loadingText.textContent = "Loading Qwen3-0.6B… first load may take a while on CPU.";
    loadingBanner.classList.add("visible");
    modelReady = false;
  } else if (status.error) {
    sideStatus.textContent = "Load failed";
    loadingText.textContent = "Model loading failed. Click “Load / retry model” to retry.";
    loadingBanner.classList.add("visible");
    modelReady = false;
    showError("Model load error: " + status.error.split("\n").slice(-2).join(" ").slice(0, 500));
  } else {
    sideStatus.textContent = "Not loaded";
    loadingText.textContent = "Model is not loaded yet.";
    loadingBanner.classList.add("visible");
    modelReady = false;
  }
  sendButton.disabled = busy || !modelReady;
}
async function refreshStatus() {
  try {
    const response = await fetch("/api/status");
    setStatus(await response.json());
  } catch (_) {
    document.getElementById("sideStatus").textContent = "Server unavailable";
  }
}
function showError(message) {
  const old = document.querySelector(".error-note");
  if (old) old.remove();
  const node = document.createElement("div");
  node.className = "error-note";
  node.textContent = message;
  messagesEl.appendChild(node);
}
function appendMessage(role, content, meta = "") {
  welcomeEl.style.display = "none";
  const row = document.createElement("div");
  row.className = "message-row " + role;
  const avatar = document.createElement("div");
  avatar.className = "avatar";
  avatar.textContent = role === "user" ? "Y" : "A";
  const body = document.createElement("div");
  body.className = "message-content";
  body.textContent = content;
  if (meta) {
    const m = document.createElement("div");
    m.className = "message-meta";
    m.textContent = meta;
    body.appendChild(m);
  }
  row.append(avatar, body);
  messagesEl.appendChild(row);
  scrollBottom();
  return row;
}
function addTyping() {
  const row = appendMessage("assistant", "");
  const content = row.querySelector(".message-content");
  const typing = document.createElement("span");
  typing.className = "typing";
  typing.innerHTML = "<i></i><i></i><i></i>";
  content.appendChild(typing);
  return row;
}
function scrollBottom() {
  const scroll = document.getElementById("chatScroll");
  scroll.scrollTop = scroll.scrollHeight;
}
async function sendMessage(text) {
  text = text.trim();
  if (!text || busy) return;
  if (!modelReady) {
    showError("The model is still loading. Please wait until the status says Model ready.");
    return;
  }
  busy = true;
  sendButton.disabled = true;
  input.value = "";
  resizeInput();
  history.push({role: "user", content: text});
  appendMessage("user", text);
  const typingRow = addTyping();
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({message: text, history: history.slice(0, -1)})
    });
    const result = await response.json();
    typingRow.remove();
    if (!response.ok || !result.ok) {
      showError(result.error || "The request failed.");
    } else {
      history.push({role: "assistant", content: result.answer});
      appendMessage("assistant", result.answer, `${result.elapsed_seconds}s · ${result.device} · ${result.model}`);
    }
  } catch (error) {
    typingRow.remove();
    showError("Could not reach the local server: " + error.message);
  } finally {
    busy = false;
    sendButton.disabled = !modelReady;
    input.focus();
  }
}
function resizeInput() {
  input.style.height = "auto";
  input.style.height = Math.min(input.scrollHeight, 180) + "px";
}
form.addEventListener("submit", event => {
  event.preventDefault();
  sendMessage(input.value);
});
input.addEventListener("input", resizeInput);
input.addEventListener("keydown", event => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});
document.querySelectorAll(".suggestion").forEach(button => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt || "";
    resizeInput();
    input.focus();
  });
});
function clearChat() {
  if (busy) return;
  history.length = 0;
  messagesEl.innerHTML = "";
  welcomeEl.style.display = "";
}
document.getElementById("newChat").addEventListener("click", clearChat);
document.getElementById("clearChat").addEventListener("click", clearChat);
document.getElementById("loadModel").addEventListener("click", async () => {
  try {
    loadingBanner.classList.add("visible");
    loadingText.textContent = "Starting model load…";
    await fetch("/api/load", {method: "POST"});
    await refreshStatus();
  } catch (error) {
    showError("Could not start model load: " + error.message);
  }
});
refreshStatus();
statusTimer = setInterval(refreshStatus, 2500);
