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
import services.auth_db as auth_db
import gesture_detector

ISHARA_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(ISHARA_DIR)
SECRET_FILE = os.path.join(ISHARA_DIR, ".flask_secret")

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


gesture_detector.camera.release()
auth_db.init_db()

app = Flask(__name__)
app.secret_key = _get_secret_key()

latest_jpeg_frame = None
current_gesture = "--"


def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    user = auth_db.get_user_by_id(uid)
    if not user:
        session.clear()
        return None
    return user


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not get_current_user():
            if request.path in ("/current-gesture", "/translations") or request.is_json:
                return jsonify({"error": "Authentication required"}), 401
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


@app.context_processor
def inject_user():
    return {"current_user": get_current_user()}


@app.route("/assets/<path:filename>")
def serve_assets(filename):
    for assets_dir in (os.path.join(REPO_ROOT, "assets"), os.path.join(ISHARA_DIR, "assets")):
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
    gesture_detector.camera.release()
    if get_current_user():
        return redirect(url_for("home"))
    return redirect(url_for("login"))


@app.route("/home")
@login_required
def home():
    gesture_detector.camera.release()
    return render_template("home.html")


@app.route("/about")
def about():
    gesture_detector.camera.release()
    return render_template("about.html")


@app.route("/modes")
@login_required
def modes():
    gesture_detector.camera.release()
    return render_template("modes.html")


@app.route("/current-gesture")
@login_required
def get_current_gesture():
    return jsonify(current_gesture)


@app.route("/sign-translator")
@login_required
def sign_translator():
    gesture_detector.camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    for _ in range(8):
        gesture_detector.camera.read()
    user = get_current_user()
    history = auth_db.get_user_translations(user["id"], limit=10)
    return render_template("sign_translator.html", gesture=current_gesture, history=history)


def generate_camera_stream(user_id):
    global latest_jpeg_frame, current_gesture
    last_saved = None
    last_saved_at = 0.0
    while True:
        annotated, _, _, _, detected_name = gesture_detector.process_frame()
        if detected_name is not None and detected_name != "":
            current_gesture = detected_name
            now = time.time()
            if detected_name != last_saved or (now - last_saved_at) > 4.0:
                auth_db.add_translation(user_id, "sign", detected_name)
                last_saved = detected_name
                last_saved_at = now
        else:
            current_gesture = "--"

        ok, encoded = cv2.imencode(".jpg", annotated)
        frame = encoded.tobytes() if ok else None
        if frame is not None:
            latest_jpeg_frame = frame
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame + b"\r\n\r\n"
            )
        elif latest_jpeg_frame is not None:
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + latest_jpeg_frame + b"\r\n\r\n"
            )


@app.route("/camera-feed")
@login_required
def camera_feed():
    user = get_current_user()
    return Response(
        generate_camera_stream(user["id"]),
        mimetype="multipart/x-mixed-replace; boundary=frame",
    )


@app.route("/speech-to-text")
@login_required
def speech_to_text():
    gesture_detector.camera.release()
    user = get_current_user()
    history = auth_db.get_user_translations(user["id"], limit=10)
    return render_template("speech_to_text.html", history=history)


@app.route("/translations", methods=["GET", "POST", "DELETE"])
@login_required
def translations():
    user = get_current_user()
    if request.method == "POST":
        payload = request.get_json(silent=True) or {}
        mode = payload.get("mode", "voice")
        content = payload.get("content", "")
        auth_db.add_translation(user["id"], mode, content)
        return jsonify({"items": auth_db.get_user_translations(user["id"], limit=15)})
    if request.method == "DELETE":
        auth_db.clear_user_translations(user["id"])
        return jsonify({"items": []})
    return jsonify({"items": auth_db.get_user_translations(user["id"], limit=15)})


@app.route("/login", methods=["GET", "POST"])
def login():
    gesture_detector.camera.release()
    if get_current_user():
        return redirect(url_for("home"))
    if request.method == "POST":
        req_email = request.form.get("email", "")
        req_password = request.form.get("password", "")
        user = auth_db.authenticate_user(req_email, req_password)
        if user:
            session["user_id"] = user["id"]
            return redirect(url_for("home"))
        return render_template(
            "login.html",
            error="Invalid email or password.",
            email=req_email,
        )
    return render_template("login.html", error=None, email="")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    gesture_detector.camera.release()
    if get_current_user():
        return redirect(url_for("home"))
    if request.method == "POST":
        full_name = (request.form.get("full_name") or "").strip()
        req_email = (request.form.get("email") or "").strip().lower()
        req_password = request.form.get("password") or ""
        user_role = request.form.get("user_role") or "Student"
        communication_mode = request.form.get("communication_mode") or "Sign Language User"
        gender = request.form.get("gender") or ""

        if not full_name or not req_email or len(req_password) < 8:
            return render_template(
                "signup.html",
                error="Please fill in all required fields (password must be at least 8 characters).",
                full_name=full_name,
                email=req_email,
            )

        if auth_db.get_user_by_email(req_email):
            return render_template(
                "signup.html",
                error="An account with this email already exists.",
                full_name=full_name,
                email=req_email,
            )

        user = auth_db.create_user(
            name=full_name,
            email=req_email,
            password=req_password,
            role=user_role,
            preference=communication_mode,
            gender=gender,
        )
        if not user:
            return render_template(
                "signup.html",
                error="Could not create account. Please try again.",
                full_name=full_name,
                email=req_email,
            )
        session["user_id"] = user["id"]
        return redirect(url_for("home"))

    return render_template("signup.html", error=None, full_name="", email="")


@app.route("/logout")
def logout():
    gesture_detector.camera.release()
    session.clear()
    return redirect(url_for("login"))


@app.route("/profile")
@login_required
def profile():
    gesture_detector.camera.release()
    user = get_current_user()
    saved_items = auth_db.get_user_translations(user["id"], limit=20)
    return render_template(
        "profile.html",
        userinfo=user,
        translations=saved_items,
        notice=request.args.get("notice"),
        error=request.args.get("error"),
    )


@app.route("/profile/update", methods=["POST"])
@login_required
def update_profile():
    user = get_current_user()
    auth_db.update_user_profile(
        user_id=user["id"],
        name=request.form.get("full_name") or user["name"],
        role=request.form.get("user_role") or user["role"],
        preference=request.form.get("communication_mode") or user["preference"],
        dob=request.form.get("dob") or "",
        gender=request.form.get("gender") or "",
        linkedin=request.form.get("linkedin_url") or "",
        bio=request.form.get("bio") or "",
    )
    return redirect(url_for("profile", notice="Profile updated."))


@app.route("/profile/password", methods=["POST"])
@login_required
def update_password():
    user = get_current_user()
    current_pw = request.form.get("current_password") or ""
    new_pw = request.form.get("new_password") or ""
    confirm_pw = request.form.get("confirm_password") or ""
    if new_pw != confirm_pw:
        return redirect(url_for("profile", error="New passwords do not match."))
    if not auth_db.update_user_password(user["id"], current_pw, new_pw):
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
