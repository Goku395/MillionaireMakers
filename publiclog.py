"""Public read-only log page (Python 3 port)."""
import time

from flask import Flask, Response, render_template

import configuration

app = Flask(__name__)
_cache = {"text": "", "read_at": 0.0}


def get_log_text():
    if time.time() - _cache["read_at"] > configuration.LOG_CACHE_LIFETIME:
        try:
            with open(configuration.LOG_FILE_NAME, "r", encoding="utf-8") as f:
                _cache["text"] = f.read()
        except FileNotFoundError:
            _cache["text"] = "No draw has been started yet."
        _cache["read_at"] = time.time()
    return _cache["text"]


@app.route("/")
def public_log():
    return render_template("publiclog.html", log=get_log_text())


@app.route("/get_log")
def get_log():
    return Response(get_log_text(), mimetype="text/plain")


if __name__ == "__main__":
    app.run(debug=configuration.DEBUG, host=configuration.PUBLIC_LOG_HOST,
            port=configuration.PUBLIC_LOG_PORT)
