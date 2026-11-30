import os
import webbrowser
from flask import Flask, Response, abort, jsonify, render_template, request, send_from_directory
import cv2
import backend.mongo as mongo
import backend.fpwd as fpwd
import body

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(BASE_DIR)

username, email, password, disability, role, dob, slink, llink, glink, bio, gender = (
    "", "", "", "", "", "", "", "", "", "", ""
)
video_camera = None
global_frame = None
image, pred_img, original, crop_bg, label = None, None, None, None, None

body.cap.release()

app = Flask(__name__)


@app.route("/assets/<path:filename>")
def serve_assets(filename):
    for assets_dir in (os.path.join(REPO_ROOT, "assets"), os.path.join(BASE_DIR, "assets")):
        candidate = os.path.join(assets_dir, filename)
        if os.path.isfile(candidate):
            return send_from_directory(assets_dir, filename)
    abort(404)


@app.route("/home")
def index():
    body.cap.release()
    return render_template("index.html")


@app.route("/label")
def label_text():
    return jsonify(label)


@app.route("/translate")
def translate():
    body.cap = body.cv2.VideoCapture(0, cv2.CAP_DSHOW)
    txt = label_text()
    return render_template("video_out.html", txt=txt.json)


def gen_vid():
    global video_camera, global_frame, label
    while True:
        global image, pred_img, original, crop_bg, name
        image, pred_img, original, crop_bg, name = body.collectData()
        if name is not None and name != "":
            label = name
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
def video():
    return Response(
        gen_vid(), mimetype="multipart/x-mixed-replace; boundary=frame"
    )


@app.route("/about")
def about():
    body.cap.release()
    return render_template("about_us.html")


@app.route("/signup")
def sign_up():
    body.cap.release()
    return render_template("sign_up.html")


@app.route("/")
def login():
    body.cap.release()
    return render_template("login.html", userinfo=None, accept=None)


@app.route("/profile")
def profile():
    body.cap.release()
    userinfo = mongo.show(email)
    return render_template("profile.html", userinfo=userinfo)


@app.route("/choice")
def choice():
    return render_template("choice.html")


@app.route("/audio")
def audio():
    body.cap.release()
    return render_template("audio_out.html")


@app.route("/validate", methods=["POST"])
def validate_sign():
    req_email = request.form["email"]
    req_password = request.form["password"]
    if mongo.validate(req_email, req_password):
        userinfo = mongo.show(req_email)
        return render_template(
            "login.html",
            accept="success",
            userinfo=userinfo,
            email=req_email,
            password=req_password,
        )
    return render_template(
        "login.html",
        accept="failed",
        userinfo=None,
        email=req_email,
        password=None,
    )


@app.route("/signup", methods=["POST"])
def getvalue():
    global username, email, password, disability, role, gender
    username = request.form["name"]
    email = request.form["email"]
    password = request.form["password"]
    disability = request.form["inputDisability"]
    role = request.form["inputRole"]
    gender = request.form["gender"]
    if username and email and password and disability and role:
        if not mongo.check(email):
            return render_template(
                "sign_up.html", accept="exist", email=email, username=username
            )
        fpwd.otp(email)
        return render_template(
            "sign_up.html", accept="otp", email=email, username=username
        )
    return render_template(
        "sign_up.html", accept="failed", email=email, username=username
    )


@app.route("/otp", methods=["POST"])
def otp():
    req_otp = request.form["otp"]
    slink = "https://www.facebook.com/"
    llink = "https://www.linkedin.com/"
    glink = "https://www.github.com/"
    if req_otp == str(fpwd.otp):
        if mongo.insert(
            username, email, password, disability, role, dob, slink, llink, glink, bio, gender
        ):
            return render_template(
                "sign_up.html", accept="success", email=email, username=username
            )
    return render_template(
        "sign_up.html", accept="otp-failed", email=email, username=username
    )


@app.route("/forgot")
def forgot():
    return render_template("login.html", accept="forgot", userinfo=None)


@app.route("/forgotpass", methods=["POST"])
def forgotpass():
    req_email = request.form["f_email"]
    if not mongo.check(req_email):
        fpwd.sendmail(req_email)
        return render_template(
            "login.html", accept="sent", userinfo=None, email=req_email, password=None
        )
    return render_template(
        "login.html", accept="not", userinfo=None, email=req_email, password=None
    )


@app.route("/changepass", methods=["POST"])
def changepass():
    req_password = request.form["new_password"]
    req_email = request.form["chg_email"]
    mongo.updatepwd(req_email, req_password)
    userinfo = mongo.show(req_email)
    return render_template("profile.html", userinfo=userinfo)


@app.route("/update", methods=["POST"])
def update():
    req_name = request.form["name"]
    req_email = request.form["up_email"]
    req_role = request.form["role"]
    req_disability = request.form["disability"]
    req_dob = request.form["dob"]
    req_bio = request.form["bio"]
    req_slink = request.form["slink"]
    req_llink = request.form["llink"]
    req_glink = request.form["glink"]
    req_gender = request.form["gender"]
    mongo.update(
        req_name,
        req_email,
        req_disability,
        req_role,
        req_dob,
        req_slink,
        req_llink,
        req_glink,
        req_bio,
        req_gender,
    )
    userinfo = mongo.show(req_email)
    return render_template("profile.html", userinfo=userinfo)


if __name__ == "__main__":
    if not os.environ.get("NO_BROWSER"):
        webbrowser.open("http://127.0.0.1:5000/home")
    app.run(host="0.0.0.0", threaded=True, port=5000, debug=False)
