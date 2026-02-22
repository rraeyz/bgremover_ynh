from flask import Flask, request, jsonify, render_template
from rembg import remove, new_session
from PIL import Image, ImageFilter
import io
import os
import base64
import threading

app = Flask(__name__, static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "bmp", "gif"}

MODELS = {
    "birefnet-general": {
        "label": "BiRefNet",
        "badge": "Önerilen",
        "desc": "Logo, ürün, grafik ve genel amaçlı",
        "alpha_matting_default": False,
    },
    "bria-rmbg": {
        "label": "BRIA RMBG",
        "badge": "Portre",
        "desc": "İnsan fotoğrafı ve portre",
        "alpha_matting_default": False,
    },
    "isnet-general-use": {
        "label": "ISNet",
        "badge": "Saç / Detay",
        "desc": "İnce saç, tüy ve detaylı kenarlar",
        "alpha_matting_default": False,
    },
    "u2net": {
        "label": "U²Net",
        "badge": "Hızlı",
        "desc": "Genel kullanım, hızlı işlem",
        "alpha_matting_default": False,
    },
}

MODEL_CACHE_DIR = os.path.expanduser("~/.u2net")

def model_is_ready(model_name: str) -> bool:
    path = os.path.join(MODEL_CACHE_DIR, f"{model_name}.onnx")
    return os.path.exists(path) and os.path.getsize(path) > 1024 * 1024

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

_sessions: dict = {}
_downloading: set = set()
_dl_lock = threading.Lock()

def get_session(model_name: str):
    if model_name not in _sessions:
        _sessions[model_name] = new_session(model_name)
    return _sessions[model_name]

def _download_model(model_name: str) -> None:
    with _dl_lock:
        _downloading.add(model_name)
    try:
        new_session(model_name)
    finally:
        _downloading.discard(model_name)

def high_quality_remove(input_bytes: bytes, model_name: str, use_alpha_matting: bool) -> bytes:
    session = get_session(model_name)
    kwargs: dict = dict(session=session, post_process_mask=True)
    if use_alpha_matting:
        kwargs.update(
            alpha_matting=True,
            alpha_matting_foreground_threshold=240,
            alpha_matting_background_threshold=10,
            alpha_matting_erode_size=10,
        )
    raw_out = remove(input_bytes, **kwargs)
    orig   = Image.open(io.BytesIO(input_bytes)).convert("RGBA")
    result = Image.open(io.BytesIO(raw_out)).convert("RGBA")
    r, g, b, _ = orig.split()
    _, _, _, a  = result.split()
    if use_alpha_matting:
        a = a.filter(ImageFilter.GaussianBlur(radius=0.5))
    final = Image.merge("RGBA", (r, g, b, a)).resize(orig.size, Image.LANCZOS)
    buf = io.BytesIO()
    final.save(buf, format="PNG", optimize=False, compress_level=1)
    return buf.getvalue()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/model-status")
def model_status():
    return jsonify({
        name: {"ready": model_is_ready(name), "downloading": name in _downloading}
        for name in MODELS
    })

@app.route("/remove-bg", methods=["POST"])
def remove_bg():
    if "image" not in request.files:
        return jsonify({"error": "Görsel bulunamadı"}), 400
    file = request.files["image"]
    if not file.filename:
        return jsonify({"error": "Dosya seçilmedi"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Desteklenmeyen format. PNG, JPG, WEBP, BMP desteklenir."}), 400
    model_name = request.form.get("model", "birefnet-general")
    if model_name not in MODELS:
        model_name = "birefnet-general"
    # BiRefNet ve BRIA RMBG CPU sunucularda devre dışı
    if model_name in ("birefnet-general", "bria-rmbg"):
        return jsonify({"error": f"'{MODELS[model_name]['label']}' modeli CPU sunucularda devre dışı bırakıldı. ISNet veya U²Net kullanın."}), 400
    if not model_is_ready(model_name):
        if model_name not in _downloading:
            threading.Thread(target=_download_model, args=(model_name,), daemon=True).start()
        label = MODELS[model_name]["label"]
        return jsonify({
            "error": f"'{label}' modeli şu an indiriliyor. Lütfen birkaç dakika bekleyip tekrar deneyin."
        }), 503
    use_alpha = request.form.get("alpha_matting", "false").lower() == "true"
    try:
        input_bytes = file.read()
        orig_img    = Image.open(io.BytesIO(input_bytes))
        orig_w, orig_h = orig_img.size
        output_bytes = high_quality_remove(input_bytes, model_name, use_alpha)
        output_b64   = base64.b64encode(output_bytes).decode()
        return jsonify({
            "success": True,
            "image": f"data:image/png;base64,{output_b64}",
            "original_size": f"{orig_w}×{orig_h}",
            "file_size_kb": round(len(output_bytes) / 1024, 1),
        })
    except Exception as exc:
        app.logger.exception("remove-bg hatası")
        return jsonify({"error": f"İşlem hatası: {exc}"}), 500

if __name__ == "__main__":
    print("🚀 Arkaplan Kaldırıcı — http://localhost:5000")
    app.run(debug=False, host="0.0.0.0", port=5000)
