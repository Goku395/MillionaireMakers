"""Verify (or simulate) a draw offline.

  python3 verify.py comment_ids.txt <block_hash>   # check a real draw
  python3 verify.py --demo                         # fake entries + fake hash
"""
import argparse
import hashlib
import os
import random
import string
import sys
import tempfile


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def pick_winner(ids, block_hash):
    index = int(block_hash, 16) % len(ids)
    return index + 1, ids[index]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("file", nargs="?")
    p.add_argument("block_hash", nargs="?")
    p.add_argument("--demo", action="store_true")
    a = p.parse_args()

    if a.demo:
        ids = ["".join(random.choices(string.ascii_lowercase + string.digits, k=7))
               for _ in range(1000)]
        a.file = os.path.join(tempfile.gettempdir(), "demo_comment_ids.txt")
        with open(a.file, "w") as f:
            f.write("\n".join(ids) + "\n")
        a.block_hash = "%064x" % random.getrandbits(256)
    elif not (a.file and a.block_hash):
        sys.exit(p.format_usage())

    with open(a.file) as f:
        ids = [line.strip() for line in f if line.strip()]
    index, winner = pick_winner(ids, a.block_hash)
    print("File SHA-256:", sha256_file(a.file))
    print("Participants:", len(ids))
    print("Block hash:  ", a.block_hash)
    print("Winner index:", index)
    print("Winner comment id:", winner)


if __name__ == "__main__":
    main()
