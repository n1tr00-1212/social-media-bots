import json
import random
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

import requests

HERE = Path(__file__).parent
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
CSRF_RE = re.compile(r'"csrf":\{"token":"([^"]+)"')

proxy_lock = threading.Lock()
proxies = []


def normalize_proxy(line):
    line = line.strip()
    if not line:
        return ""
    if "://" in line:
        return line
    parts = line.split(":")
    if len(parts) == 4:
        host, port, user, pw = parts
        return f"http://{user}:{pw}@{host}:{port}"
    if len(parts) == 2:
        return f"http://{parts[0]}:{parts[1]}"
    return line


def next_proxy():
    with proxy_lock:
        if not proxies:
            return ""
        return random.choice(proxies)


def request(sess, method, url, **kw):
    last = None
    for _ in range(3):
        try:
            return sess.request(method, url, timeout=20, **kw)
        except Exception as e:
            last = e
            time.sleep(0.5)
    raise RuntimeError(str(last))


def make_session(cookies, proxy):
    s = requests.Session()
    if proxy:
        s.proxies = {"http": proxy, "https": proxy}
    for k, v in cookies.items():
        s.cookies.set(k, v, domain=".chess.com")
    return s


def csrf_token(sess, target):
    for url in (f"https://www.chess.com/member/{target}", "https://www.chess.com/home"):
        try:
            r = request(sess, "GET", url, headers={"User-Agent": UA, "Accept": "text/html"})
        except Exception:
            continue
        m = CSRF_RE.search(r.text)
        if m:
            return m.group(1)
    return None


def follow_action(account, target, proxy):
    name = account.get("username", "?")
    cookies = account.get("cookies") or {}
    if "PHPSESSID" not in cookies:
        return name, "no session cookie"
    sess = make_session(cookies, proxy)
    token = csrf_token(sess, target)
    if not token:
        return name, "not logged in / no csrf token"

    headers = {
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.chess.com",
        "Referer": f"https://www.chess.com/member/{target}",
        "User-Agent": UA,
        "x-chesscom-csrf-token": token,
    }
    for attempt in range(2):
        try:
            r = request(sess, "POST", f"https://www.chess.com/callback/member/track/{target}",
                        headers=headers)
        except Exception as e:
            return name, f"error: {e}"
        try:
            msg = r.json().get("message", "")
        except Exception:
            msg = r.text[:100]
        low = msg.lower()
        if r.status_code == 200:
            if "now following" in low:
                return name, "ok: " + msg
            if "already following" in low:
                return name, "already following"
            return name, msg or "ok"
        if r.status_code == 403 and attempt == 0:
            token = csrf_token(sess, target) or token
            headers["x-chesscom-csrf-token"] = token
            continue
        return name, f"http {r.status_code}: {msg}"
    return name, "failed"


def ask_int(prompt, default=None):
    while True:
        raw = input(prompt).strip()
        if not raw and default is not None:
            return default
        if raw.isdigit():
            return int(raw)
        print("enter a number")


def main():
    target = input("username to follow: ").strip()
    if not target:
        print("no username")
        return

    accounts = [a for a in json.loads((HERE / "accounts.json").read_text(encoding="utf-8")) if a.get("cookies")]
    if not accounts:
        print("no accounts with cookies in accounts.json")
        return

    followers = ask_int(f"how many followers (max {len(accounts)}): ")
    followers = max(1, min(followers, len(accounts)))
    threads = max(1, min(ask_int("threads: ", 1), followers))

    use_proxy = input("use proxy from proxy.txt? (y/n): ").strip().lower() in ("y", "yes")
    if use_proxy:
        pf = HERE / "proxy.txt"
        if not pf.exists():
            print("proxy.txt not found")
            return
        lines = [normalize_proxy(l) for l in pf.read_text(encoding="utf-8").splitlines()
                 if l.strip() and not l.startswith("#")]
        lines = [l for l in lines if l]
        if not lines:
            print("proxy.txt is empty")
            return
        proxies.extend(lines)
        print(f"loaded {len(lines)} proxies")
    else:
        print("no proxy")

    picked = accounts[:followers]

    def task(acc):
        proxy = next_proxy() if use_proxy else ""
        return follow_action(acc, target, proxy)

    ok = 0
    with ThreadPoolExecutor(max_workers=threads) as pool:
        for name, status in pool.map(task, picked):
            if status.startswith("ok:"):
                ok += 1
            print(f"{name:20s} {status}", flush=True)
    print(f"done: {ok}/{len(picked)} followed {target}")


if __name__ == "__main__":
    main()