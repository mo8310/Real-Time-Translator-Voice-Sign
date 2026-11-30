from functools import wraps
import json
import os
import secrets
import time
import webbrowser
from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
import cv2
from dotenv import load_dotenv
import backend.db as db
import body

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(BASE_DIR)
SECRET_FILE = os.path.join(BASE_DIR, ".flask_secret")

load_dotenv(os.path.join(REPO_ROOT, ".env"))


def _get_secret_key():
    env_key = (os.environ.get("FLASK_SECRET_KEY") or "").strip()
    if env_key:
        return env_key
    if os.path.isfile(SECRET_FILE):
        with open(SECRET_FILE, "r", encoding="utf-8") as fh:
            saved = fh.read().strip()
            if saved:
                return saved
    generated = secrets.token_hex(32)
    with open(SECRET_FILE, "w", encoding="utf-8") as fh:
        fh.write(generated)
    return generated


body.cap.release()
db.init_db()

app = Flask(__name__)
app.secret_key = _get_secret_key()

global_frame = None
label = "--"


def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    user = db.get_user_by_id(uid)
    if not user:
        session.clear()
        return None
    return user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not get_current_user():
            if request.path in ("/label", "/history") or request.is_json:
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_user():
    return {"current_user": get_current_user()}


@app.route("/assets/<path:filename>")
def serve_assets(filename):
    for assets_dir in (os.path.join(REPO_ROOT, "assets"), os.path.join(BASE_DIR, "assets")):
        candidate = os.path.join(assets_dir, filename)
        if os.path.isfile(candidate):
            return send_from_directory(assets_dir, filename)
    abort(404)


@app.route("/team.json")
def serve_team_json():
    team_path = os.path.join(REPO_ROOT, "team.json")
    if not os.path.isfile(team_path):
        return jsonify([])
    with open(team_path, "r", encoding="utf-8") as fh:
        return jsonify(json.load(fh))


@app.route("/")
def root():
    body.cap.release()
    if get_current_user():
        return redirect(url_for("index"))
    return redirect(url_for("login"))


@app.route("/home")
@login_required
def index():
    body.cap.release()
    return render_template("index.html")


@app.route("/about")
def about():
    body.cap.release()
    return render_template("about_us.html")


@app.route("/choice")
@login_required
def choice():
    body.cap.release()
    return render_template("choice.html")


@app.route("/label")
@login_required
def label_text():
    return jsonify(label)


@app.route("/translate")
@login_required
def translate():
    body.cap = body.cv2.VideoCapture(0, cv2.CAP_DSHOW)
    user = get_current_user()
    history = db.get_user_translations(user["id"], limit=10)
    return render_template("video_out.html", txt=label, history=history)


def gen_vid(user_id):
    global global_frame, label
    last_saved = None
    last_saved_at = 0.0
    while True:
        image, _, _, _, name = body.collectData()
        if name is not None and name != "":
            label = name
            now = time.time()
            if name != last_saved or (now - last_saved_at) > 4.0:
                db.add_translation(user_id, "sign", name)
                last_saved = name
                last_saved_at = now
        else:
            label = "--"

        ok, encoded = cv2.imencode(".jpg", image)
        frame = encoded.tobytes() if ok else None
        if frame is not None:
            global_frame = frame
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n\r\n"
            )
        elif global_frame is not None:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + global_frame + b"\r\n\r\n"
            )


@app.route("/video")
@login_required
def video():
    user = get_current_user()
    return Response(
        gen_vid(user["id"]), mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/audio")
@login_required
def audio():
    body.cap.release()
    user = get_current_user()
    history = db.get_user_translations(user["id"], limit=10)
    return render_template("audio_out.html", history=history)


@app.route("/history", methods=["GET", "POST", "DELETE"])
@login_required
def history():
    user = get_current_user()
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        mode = payload.get("mode", "voice")
        content = payload.get("content", "")
        db.add_translation(user["id"], mode, content)
        return jsonify({"items": db.get_user_translations(user["id"], limit=15)})
    if request.method == "DELETE":
        db.clear_user_translations(user["id"])
        return jsonify({"items": []})
    return jsonify({"items": db.get_user_translations(user["id"], limit=15)})


@app.route("/login", methods=["GET", "POST"])
def login():
    body.cap.release()
    if get_current_user():
        return redirect(url_for("index"))
    if request.method == "POST":
        req_email = request.form.get("email", "")
        req_password = request.form.get("password", "")
        user = db.authenticate_user(req_email, req_password)
        if user:
            session["user_id"] = user["id"]
            return redirect(url_for("index"))
        return render_template(
            "login.html",
            error="Invalid email or password.",
            email=req_email,
        )
    return render_template("login.html", error=None, email="")


@app.route("/validate", methods=["POST"])
def validate_sign():
    req_email = request.form.get("email", "")
    req_password = request.form.get("password", "")
    user = db.authenticate_user(req_email, req_password)
    if user:
        session["user_id"] = user["id"]
        return redirect(url_for("index"))
    return render_template(
        "login.html",
        error="Invalid email or password.",
        email=req_email,
    )


@app.route("/signup", methods=["GET", "POST"])
def sign_up():
    body.cap.release()
    if get_current_user():
        return redirect(url_for("index"))
    if request.method == "POST":
        username = (request.form.get("name") or "").strip()
        req_email = (request.form.get("email") or "").strip().lower()
        req_password = request.form.get("password") or ""
        role = request.form.get("inputRole") or "Student"
        preference = request.form.get("inputDisability") or "Sign Language User"
        gender = request.form.get("gender") or ""

        if not username or not req_email or len(req_password) < 8:
            return render_template(
                "sign_up.html",
                error="Please fill in all required fields (password must be at least 8 characters).",
                username=username,
                email=req_email,
            )

        if db.get_user_by_email(req_email):
            return render_template(
                "sign_up.html",
                error="An account with this email already exists.",
                username=username,
                email=req_email,
            )

        user = db.create_user(
            name=username,
            email=req_email,
            password=req_password,
            role=role,
            preference=preference,
            gender=gender,
        )
        if not user:
            return render_template(
                "sign_up.html",
                error="Could not create account. Please try again.",
                username=username,
                email=req_email,
            )
        session["user_id"] = user["id"]
        return redirect(url_for("index"))

    return render_template("sign_up.html", error=None, username="", email="")


@app.route("/logout")
def logout():
    body.cap.release()
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile")
@login_required
def profile():
    body.cap.release()
    user = get_current_user()
    translations = db.get_user_translations(user["id"], limit=20)
    return render_template(
        "profile.html",
        userinfo=user,
        translations=translations,
        notice=request.args.get("notice"),
        error=request.args.get("error"),
    )


@app.route("/update", methods=["POST"])
@login_required
def update():
    user = get_current_user()
    db.update_user_profile(
        user_id=user["id"],
        name=request.form.get("name") or user["name"],
        role=request.form.get("role") or user["role"],
        preference=request.form.get("disability") or user["preference"],
        dob=request.form.get("dob") or "",
        gender=request.form.get("gender") or "",
        linkedin=request.form.get("llink") or "",
        bio=request.form.get("bio") or "",
    )
    return redirect(url_for("profile", notice="Profile updated."))


@app.route("/changepass", methods=["POST"])
@login_required
def changepass():
    user = get_current_user()
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""
    if new_pw != confirm_pw:
        return redirect(url_for("profile", error="New passwords do not match."))
    if not db.update_user_password(user["id"], current_pw, new_pw):
        return redirect(
            url_for(
                "profile",
                error="Current password is incorrect or new password is under 8 characters.",
            )
        )
    return redirect(url_for("profile", notice="Password updated successfully."))


if __name__ == "__main__":
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open("http://127.0.0.1:5000/")
    app.run(host="0.0.0.0", threaded=True, port=5000, debug=False)
