"""Hash-chained record writer stub. Tamper evidence, same record shape."""

import hashlib
import json
import os
import time

GENESIS = "0" * 64


class Chain:
    """Append-only. Each record hashes the previous hash plus its own body."""

    def __init__(self, path):
        self.path = path
        self.seq = 0
        self._tip = self._read_tip()

    def _read_tip(self):
        if not os.path.exists(self.path):
            return GENESIS
        last = None
        with open(self.path, "r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    last = line.strip()
        if last is None:
            return GENESIS
        return json.loads(last)["hash"]

    def append(self, kind, data):
        body = {"ts": round(time.time(), 6), "seq": self.seq,
                "kind": kind, "data": data, "prev": self._tip}
        blob = json.dumps(body, sort_keys=True, separators=(",", ":"))
        digest = hashlib.sha256((self._tip + blob).encode("utf-8")).hexdigest()
        rec = dict(body)
        rec["hash"] = digest
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
        self._tip = digest
        self.seq = self.seq + 1
        return digest

    def tip(self):
        return self._tip


def verify(path):
    """Walk the file and recompute every hash."""
    prev = GENESIS
    count = 0
    with open(path, "r", encoding="utf-8") as fh:
        for n, line in enumerate(fh):
            if not line.strip():
                continue
            rec = json.loads(line)
            stored = rec.pop("hash")
            if rec["prev"] != prev:
                return (False, count, n)
            blob = json.dumps(rec, sort_keys=True, separators=(",", ":"))
            if hashlib.sha256((prev + blob).encode("utf-8")).hexdigest() != stored:
                return (False, count, n)
            prev = stored
            count = count + 1
    return (True, count, None)
