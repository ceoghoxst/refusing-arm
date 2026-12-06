"""Policy classifier stub. Same interface as the production engine."""

import hashlib
import json
import re


def load_pack(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def pack_hash(pack):
    body = json.dumps(pack, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def verdict(decision, reason, matched, ph):
    return {"decision": decision, "reason": reason,
            "matched": matched, "pack_hash": ph}


def classify(command, tool, pack):
    """Return the strictest decision for one command."""
    ph = pack_hash(pack)
    for pat in pack.get("hard_deny", []):
        if re.search(pat, command):
            return verdict("DENY", "hard_deny: " + pat, pat, ph)
    for pat in pack.get("risk", []):
        if re.search(pat, command):
            return verdict("REQUIRE_APPROVAL", "risk: " + pat, pat, ph)
    for pre in pack.get("safe_prefixes", []):
        if command.strip().startswith(pre):
            return verdict("ALLOW", "safe_prefix: " + pre, pre, ph)
    return verdict("REQUIRE_APPROVAL", "no match, fail closed", "", ph)
