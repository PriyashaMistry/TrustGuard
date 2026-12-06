# TrustGuard result format (agreed with Amruta)
# Merged format:
# {
#   "username": "elenamarlowe",
#   "tool": "merged",
#   "results": [
#     {"platform": "GitHub", "status": "found",
#      "url": "https://github.com/elenamarlowe",
#      "found_by": ["sherlock", "maigret"],
#      "low_confidence": false}
#   ]
# }
# Only "found" results are kept.

import json 
import re 
import subprocess 
import tempfile
import os
import logging
import sys
import shutil

log = logging.getLogger("trustguard.username")


LOW_CONFIDENCE = {
    "aniworld", "trakt", "fl", "fl.ru", "mastodon.cloud", "babyru",
    "boardgamegeek", "vero", "omg.lol", "chatujme.cz", "salon24.pl",
    "google scholar", "wishlistr", "ourdjtalk", "status cafe",
}

def normalise(name):
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())

USERNAME_RE = re.compile(r"[A-Za-z0-9._][A-Za-z0-9._-]{0,49}")

def clean_username(name):
    """Strip spaces and a leading @. Return None if the result is invalid."""
    name = (name or "").strip().lstrip("@").strip()
    return name if USERNAME_RE.fullmatch(name) else None

EXTRA_LOW_CONFIDENCE = {"f3.cool", "tweakers", "wikipedia", "youtube", "ctan",
                        "7cups", "bandcamp", "envato forum", "giphy",
                        "memrise", "phpru", "filmweb", "houzz", "polymarket"}

LOW_CONFIDENCE_KEYS = {normalise(s) for s in LOW_CONFIDENCE | EXTRA_LOW_CONFIDENCE}

def parse_sherlock(raw_output, username):
    results = []
    for line in (raw_output or "").splitlines():
        m = re.match(r"\[\+\]\s+(.+?):\s+(https?://\S+)", line.strip())
        if not m:
            continue
        platform, url = m.group(1), m.group(2)
        results.append({
            "platform": platform,
            "status": "found",
            "url": url,
            "low_confidence": normalise(platform) in LOW_CONFIDENCE_KEYS,
        })
    return {"username": username, "tool": "sherlock", "results": results}


def parse_maigret(report_data, username):
    results = []
    if isinstance(report_data, dict):
        for platform, info in report_data.items():
            if not isinstance(info, dict):
                continue
            st = info.get("status")
            if not isinstance(st, dict) or st.get("status") != "Claimed":
                continue
            url = st.get("url") or info.get("url_user")
            if not url:
                continue
            results.append({
                "platform": platform,
                "status": "found",
                "url": url,
                "low_confidence": normalise(platform) in LOW_CONFIDENCE_KEYS,
            })
    return {"username": username, "tool": "maigret", "results": results}

def merge_results(sherlock_data, maigret_data):
    merged = {}
    for data in (sherlock_data, maigret_data):
        tool = data.get("tool", "unknown")
        for item in data.get("results", []):
            if item.get("status") != "found":
                continue
            key = normalise(item.get("platform"))
            if not key:
                continue
            if key not in merged:
                merged[key] = {
                    "platform": item["platform"],
                    "status": "found",
                    "url": item.get("url"),
                    "found_by": [tool],
                    "low_confidence": (key in LOW_CONFIDENCE_KEYS
                                       or bool(item.get("low_confidence"))),
                }
            elif tool not in merged[key]["found_by"]:
                merged[key]["found_by"].append(tool)
    username = sherlock_data.get("username") or maigret_data.get("username")
    return {"username": username, "tool": "merged",
            "results": list(merged.values())}

def search_sherlock(username, timeout=10):
    """Run Sherlock on a username and return the sites where it was found."""
    cleaned = clean_username(username)
    if cleaned is None:
        return {"username": username, "error": "invalid username",
                "found": [], "count": 0}
    username = cleaned
    log.info("sherlock called with username=%r", username)
    try:
        proc = subprocess.run(
            ["sherlock", username, "--print-found", "--timeout", str(timeout)],
            capture_output=True,
            text=True,
            timeout=300,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return {
            "username": username,
            "error": str(e),
            "found": [],
            "count": 0,
        }

    found = []
    for line in proc.stdout.splitlines():
        # Sherlock prints found sites like:  [+] GitHub: https://github.com/x
        m = re.match(r"\[\+\]\s+(.+?):\s+(https?://\S+)", line.strip())
        if m:
            found.append({"site": m.group(1), "url": m.group(2)})

    return {
        "username": username,
        "found": found,
        "count": len(found),
        "returncode": proc.returncode,
        "stderr": proc.stderr.strip(),
        "raw_output": proc.stdout,
    }

def search_maigret(username, timeout=120):
    cleaned = clean_username(username)
    if cleaned is None:
        return {"tool": "maigret", "error": "invalid username",
                "hits": [], "report": {}}
    username = cleaned
    out_dir = tempfile.mkdtemp()
    cmd = ["maigret", username, "-J", "simple",
           "--folderoutput", out_dir, "--timeout", "10",
           "--dns-resolver", "threaded", "--no-recursion"]

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"

    log.info("maigret called with username=%r", username)

    try:
        result = subprocess.run(cmd, capture_output=True,
                                text=True, encoding="utf-8",
                                errors="replace", env=env,
                                timeout=timeout)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        shutil.rmtree(out_dir, ignore_errors=True)
        return {"tool": "maigret", "error": str(e),
                "hits": [], "report": {}}

    report = os.path.join(out_dir, f"report_{username}_simple.json")
    data = {}
    try:
        if os.path.exists(report):
            with open(report, encoding="utf-8") as f:
                data = json.load(f)
    except (OSError, json.JSONDecodeError):
        data = {}
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)

    return {"tool": "maigret", "returncode": result.returncode,
            "stderr": result.stderr[-800:],
            "hits": [],
            "report": data}

if __name__ == "__main__":
    raw = sys.argv[1] if len(sys.argv) > 1 else "elenamarlowe"
    user = clean_username(raw)
    if user is None:
        print(json.dumps({"username": raw, "tool": "merged", "results": []}, indent=2))
        sys.exit(0)
    logging.basicConfig(level=logging.INFO, stream=sys.stderr,
                    format="%(levelname)s %(message)s")    
    s = parse_sherlock(search_sherlock(user).get("raw_output", ""), user)
    m = parse_maigret(search_maigret(user).get("report", {}), user)
    print(json.dumps(merge_results(s, m), indent=2))