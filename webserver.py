"""Moderator backend (Python 3 port)."""
import functools
import hmac
import re
import secrets
import sys
import threading

import praw
from flask import (Flask, Response, abort, redirect, render_template, request,
                   session, url_for)

import configuration
from drawing import DrawingThread

app = Flask(__name__)
app.secret_key = configuration.SECRET_KEY or secrets.token_hex(32)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

drawing_thread = None  # only one draw per server process
draw_lock = threading.Lock()
_readonly = None


def _same(a, b):
    return hmac.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def basic_auth_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        auth = request.authorization
        if not (auth
                and _same(auth.username or "", configuration.BASIC_AUTH_USERNAME)
                and _same(auth.password or "", configuration.BASIC_AUTH_PASSWORD)):
            return Response("Authentication required", 401,
                            {"WWW-Authenticate": 'Basic realm="Drawing backend"'})
        return view(*args, **kwargs)
    return wrapped


def make_reddit():
    return praw.Reddit(client_id=configuration.REDDIT_CLIENT_ID,
                       client_secret=configuration.REDDIT_CLIENT_SECRET,
                       redirect_uri=configuration.REDDIT_REDIRECT_URI,
                       user_agent=configuration.REDDIT_USER_AGENT)


def reddit_readonly():
    """App-only (read-only) client: used to list threads and run the draw."""
    global _readonly
    if _readonly is None:
        _readonly = praw.Reddit(client_id=configuration.REDDIT_CLIENT_ID,
                                client_secret=configuration.REDDIT_CLIENT_SECRET,
                                user_agent=configuration.REDDIT_USER_AGENT)
    return _readonly


def auth_link():
    state = secrets.token_urlsafe(16)
    session["oauth_state"] = state
    return make_reddit().auth.url(scopes=["identity"], state=state, duration="temporary")


def current_user():
    user = session.get("username")
    if not user:
        return None
    if configuration.LIMIT_MODERATION and user.lower() != configuration.MODERATOR_USERNAME.lower():
        return None
    return user


def clean_id(value):
    value = (value or "").strip().lower()
    return value if re.fullmatch(r"[a-z0-9]{1,10}", value) else None


@app.route("/")
@basic_auth_required
def homepage():
    return render_template("homepage.html", auth_link=auth_link())


@app.route("/authorize_callback")
@basic_auth_required
def check_username():
    expected = session.pop("oauth_state", "")
    if (request.args.get("error") or not expected
            or not _same(request.args.get("state", ""), expected)):
        return redirect(url_for("homepage"))

    reddit = make_reddit()
    reddit.auth.authorize(request.args.get("code", ""))
    session["username"] = reddit.user.me().name

    if current_user():
        return redirect(url_for("select_thread"))
    return render_template("checkusername.html", username=session["username"],
                           moderator=configuration.MODERATOR_USERNAME, auth_link=auth_link())


@app.route("/select_thread")
@basic_auth_required
def select_thread():
    user = current_user()
    if not user:
        return redirect(url_for("homepage"))
    submissions = [{"id": s.id, "title": s.title, "num_comments": s.num_comments}
                   for s in reddit_readonly().redditor(user).submissions.new(limit=None)]
    return render_template("selectthread.html", username=user, submissions=submissions,
                           action=url_for("confirm_thread"))


@app.route("/confirm_thread")
@basic_auth_required
def confirm_thread():
    user = current_user()
    if not user:
        return redirect(url_for("homepage"))
    submission_id = clean_id(request.args.get("submission_id"))
    cutoff = clean_id(request.args.get("cutoff_comment_id")) or ""
    if not submission_id:
        return redirect(url_for("select_thread"))

    submission = reddit_readonly().submission(id=submission_id)
    session["csrf"] = secrets.token_hex(16)
    return render_template("confirmthread.html", username=user, title=submission.title,
                           num_comments=submission.num_comments, submission_id=submission_id,
                           cutoff=cutoff, csrf=session["csrf"],
                           yes_action=url_for("start_drawing_process"),
                           no_link=url_for("select_thread"))


@app.route("/start_drawing_process", methods=["POST"])
@basic_auth_required
def start_drawing_process():
    global drawing_thread
    user = current_user()
    if not user:
        return redirect(url_for("homepage"))
    if not _same(session.get("csrf", ""), request.form.get("csrf", "")):
        abort(400)
    submission_id = clean_id(request.form.get("submission_id"))
    cutoff = clean_id(request.form.get("cutoff_comment_id")) or ""
    if not submission_id:
        return redirect(url_for("select_thread"))

    with draw_lock:
        started = drawing_thread is None
        if started:
            drawing_thread = DrawingThread(reddit_readonly(), submission_id, cutoff)
            drawing_thread.start()
    return render_template("startdrawingprocess.html", username=user, started=started)


def read_log():
    try:
        with open(configuration.LOG_FILE_NAME, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


@app.route("/log")
@basic_auth_required
def live_log():
    return render_template("immediatelog.html", log=read_log())


@app.route("/get_immediate_log")
@basic_auth_required
def get_immediate_log():
    return Response(read_log(), mimetype="text/plain")


def main():
    for name in ("BASIC_AUTH_USERNAME", "BASIC_AUTH_PASSWORD", "REDDIT_CLIENT_ID",
                 "REDDIT_CLIENT_SECRET"):
        if not getattr(configuration, name):
            sys.exit("Set %s in configuration.py" % name)
    open(configuration.LOG_FILE_NAME, "w").close()  # fresh log per server start
    app.run(debug=configuration.DEBUG, host=configuration.WEB_SERVER_HOST,
            port=configuration.WEB_SERVER_PORT)


if __name__ == "__main__":
    main()
