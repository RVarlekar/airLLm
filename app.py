import os
import threading
import time
import traceback
from pathlib import Path

from flask import Flask, jsonify, render_template, request

APP_DIR = Path(__file__).resolve().parent
MODEL_ID = os.environ.get("AIRLLM_MODEL_ID", "Qwen/Qwen3-0.6B")
MAX_INPUT_LENGTH = int(os.environ.get("AIRLLM_MAX_INPUT_LENGTH", "512"))
MAX_NEW_TOKENS = int(os.environ.get("AIRLLM_MAX_NEW_TOKENS", "160"))

app = Flask(__name__, template_folder="templates", static_folder="static")
_model = None
_model_error = None
_model_lock = threading.Lock()
_generation_lock = threading.Lock()
_loading = False


def get_model_status():
    return {
        "loaded": _model is not None,
        "loading": _loading,
        "error": _model_error,
        "model": MODEL_ID,
        "device": "CPU",
    }


def load_model():
    """Load AirLLM once. Called in a background thread so the UI can open immediately."""
    global _model, _model_error, _loading
    with _model_lock:
        if _model is not None or _loading:
            return
        _loading = True
        _model_error = None
    try:
        import torch
        from airllm import AutoModel

        model = AutoModel.from_pretrained(
            MODEL_ID,
            device="cpu",
            dtype=torch.float32,
        )
        _model = model
    except Exception:
        _model_error = traceback.format_exc()
    finally:
        _loading = False


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/status")
def status():
    return jsonify(get_model_status())


@app.post("/api/load")
def start_load():
    global _loading
    if _model is not None:
        return jsonify({"ok": True, "message": "Model is already loaded.", **get_model_status()})
    if not _loading:
        threading.Thread(target=load_model, daemon=True).start()
    return jsonify({"ok": True, "message": "Model loading started. This can take a while on CPU.", **get_model_status()})


@app.post("/api/chat")
def chat():
    if _model is None:
        return jsonify({
            "ok": False,
            "error": "The model is not ready yet. Wait for loading to finish, or use Load model.",
        }), 503

    data = request.get_json(silent=True) or {}
    prompt = str(data.get("message", "")).strip()
    history = data.get("history", [])
    if not prompt:
        return jsonify({"ok": False, "error": "Please enter a message."}), 400
    if len(prompt) > 12000:
        return jsonify({"ok": False, "error": "Message is too long (maximum 12,000 characters)."}), 400

    # Use recent turns to provide lightweight conversational context.
    context_lines = []
    if isinstance(history, list):
        for item in history[-8:]:
            if not isinstance(item, dict):
                continue
            role = "User" if item.get("role") == "user" else "Assistant"
            content = str(item.get("content", "")).strip()
            if content:
                context_lines.append(f"{role}: {content[:2000]}")
    conversation = "\n".join(context_lines)
    full_prompt = (
        "You are a helpful AI assistant. Answer clearly and concisely.\n"
        + (f"Conversation so far:\n{conversation}\n" if conversation else "")
        + f"User: {prompt}\nAssistant:"
    )

    started = time.perf_counter()
    try:
        import torch
        with _generation_lock:
            inputs = _model.tokenizer(
                [full_prompt],
                return_tensors="pt",
                return_attention_mask=False,
                truncation=True,
                max_length=MAX_INPUT_LENGTH,
                padding=False,
            )
            input_ids = inputs["input_ids"].to("cpu")
            with torch.inference_mode():
                result = _model.generate(
                    input_ids,
                    max_new_tokens=MAX_NEW_TOKENS,
                    use_cache=True,
                    return_dict_in_generate=True,
                )
            sequences = result.sequences
            # AirLLM returns the prompt plus generated tokens. Slice off prompt tokens.
            generated_ids = sequences[0][input_ids.shape[-1]:]
            answer = _model.tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
            # Some model/tokenizer combinations may return no sliced text; retain a safe fallback.
            if not answer:
                decoded = _model.tokenizer.decode(sequences[0], skip_special_tokens=True).strip()
                answer = decoded[len(full_prompt):].strip() if decoded.startswith(full_prompt) else decoded
    except Exception as exc:
        return jsonify({"ok": False, "error": f"Generation failed: {exc}", "details": traceback.format_exc()}), 500

    elapsed = time.perf_counter() - started
    if not answer:
        answer = "(The model returned an empty response. Try a shorter prompt or increase AIRLLM_MAX_NEW_TOKENS.)"
    return jsonify({
        "ok": True,
        "answer": answer,
        "elapsed_seconds": round(elapsed, 2),
        "model": MODEL_ID,
        "device": "CPU",
    })


def start_model_loading():
    threading.Thread(target=load_model, daemon=True).start()


if __name__ == "__main__":
    # Local-only binding: this server is not exposed to the network.
    start_model_loading()
    app.run(host="127.0.0.1", port=int(os.environ.get("AIRLLM_PORT", "7860")), debug=False, threaded=True)
