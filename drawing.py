"""Millionaire Makers drawing logic (Python 3 port)."""
import hashlib
import threading
import traceback
from time import gmtime, sleep, strftime

import requests

import configuration

_log_lock = threading.Lock()


def log(message=""):
    line = str(message)
    with _log_lock:
        with open(configuration.LOG_FILE_NAME, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    print(line, flush=True)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(16384), b""):
            h.update(chunk)
    return h.hexdigest()


def pick_winner(comment_ids, block_hash):
    """Same formula as the original: 1 + (hash mod n). Returns (1-based index, id)."""
    if not comment_ids:
        raise ValueError("No entries")
    index = int(block_hash, 16) % len(comment_ids)
    return index + 1, comment_ids[index]


def collect_comment_ids(reddit, submission_id, cutoff_comment_id=""):
    """Top-level comment ids, oldest first, up to and including the cutoff comment."""
    submission = reddit.submission(id=submission_id)
    submission.comments.replace_more(limit=None)
    top_level = sorted(
        (c for c in submission.comments if c.parent_id == "t3_" + submission_id),
        key=lambda c: (c.created_utc, c.id),
    )
    ids = []
    for comment in top_level:
        ids.append(comment.id)
        if cutoff_comment_id and comment.id == cutoff_comment_id:
            return ids
    if cutoff_comment_id:
        raise ValueError("Cutoff comment %s is not a top-level comment of this thread"
                         % cutoff_comment_id)
    return ids


# ---- Bitcoin block source (Esplora API) ------------------------------------

def _api(path):
    url = configuration.BLOCK_API_URL.rstrip("/") + path
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response.text.strip()


def _retry(fn, what):
    while True:
        try:
            return fn()
        except requests.RequestException as exc:
            log("%s failed (%s); retrying in %ss..." % (what, exc, configuration.POLL_INTERVAL))
            sleep(configuration.POLL_INTERVAL)


def tip_height():
    return _retry(lambda: int(_api("/blocks/tip/height")), "Fetching chain height")


def wait_for_height(target):
    while True:
        height = tip_height()
        if height >= target:
            return height
        log("Chain height %d, waiting for %d..." % (height, target))
        sleep(configuration.POLL_INTERVAL)


def best_chain_hash(height):
    """Hash of the block at `height` on the best chain (so a reorg can't fool us)."""
    return _retry(lambda: _api("/block-height/%d" % height), "Fetching block hash")


# ---- The draw ----------------------------------------------------------------

def upload_dropbox(path):
    token = getattr(configuration, "DROPBOX_ACCESS_TOKEN", "")
    if not token:
        return None
    try:
        import dropbox
        dbx = dropbox.Dropbox(token)
        name = "/" + path
        with open(path, "rb") as f:
            dbx.files_upload(f.read(), name)
        return dbx.sharing_create_shared_link_with_settings(name).url
    except Exception as exc:  # optional feature, never block the draw
        log("Dropbox upload failed: %s" % exc)
        return None


class DrawingThread(threading.Thread):
    def __init__(self, reddit, submission_id, cutoff_comment_id=""):
        super().__init__(daemon=True)
        self.reddit = reddit
        self.submission_id = submission_id
        self.cutoff_comment_id = cutoff_comment_id

    def run(self):
        try:
            self._draw()
        except Exception:
            log("DRAW FAILED:\n" + traceback.format_exc())

    def _draw(self):
        log("Getting comment ids...\n")
        ids = collect_comment_ids(self.reddit, self.submission_id, self.cutoff_comment_id)

        filename = "comment_ids-" + strftime("%d-%b-%Y-%H-%M-%S", gmtime()) + ".txt"
        with open(filename, "w") as f:
            for comment_id in ids:
                f.write(comment_id + "\n")

        link = upload_dropbox(filename)
        log("Participants: %d" % len(ids))
        log("Comment IDs file: %s" % filename)
        if link:
            log("Comment IDs link: %s" % link)
        log("Comment IDs SHA-256: %s\n" % sha256_file(filename))

        start = tip_height()
        winner_height = start + configuration.WINNER_BLOCK
        log("Chain height at start: %d. Winner block height: %d\n" % (start, winner_height))

        wait_for_height(winner_height)
        log("Winner block mined.")
        if configuration.CONFIRMATION_BLOCKS:
            log("Waiting for %d confirmations..." % configuration.CONFIRMATION_BLOCKS)
            wait_for_height(winner_height + configuration.CONFIRMATION_BLOCKS)
            log("Confirmation completed.\n")

        final_hash = best_chain_hash(winner_height)
        log("Winning hash is: %s" % final_hash)

        index, winner_id = pick_winner(ids, final_hash)
        log("Participants: %d" % len(ids))
        log("Winner index: %d" % index)
        log("Winner comment id: %s\n" % winner_id)

        while True:
            try:
                author = self.reddit.comment(id=winner_id).author
                break
            except Exception as exc:
                log("Comment lookup failed (%s); retrying..." % exc)
                sleep(configuration.POLL_INTERVAL)
        log("Winner is: %s" % (author.name if author else "[deleted]"))
        log("\nVerify: python3 verify.py %s %s" % (filename, final_hash))
