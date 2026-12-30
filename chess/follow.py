import requests,re,json,colorama
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

banner = r"""
____ _  _ ____ ____ ____ 
|    |__| |___ [__  [__  
|___ |  | |___ ___] ___] 
                         
    get owned by n1tr00 uWu                                                                                          
""" 

def colors():
    colorama.init(autoreset=True)
    return colorama.Fore.BLUE, colorama.Fore.GREEN, colorama.Fore.RED


BLUE, GREEN, RED = colors()
print(BLUE + banner)




def load_cookies():
    accounts_file = Path(__file__).parent / "accounts.json"
    if not accounts_file.exists():
        return []
    accounts = json.loads(accounts_file.read_text(encoding="utf-8"))
    return [a for a in accounts if a.get("cookies")]


def parse_cookies(cookies):
    s = requests.Session()
    for k, v in cookies.items():
        s.cookies.set(k, v, domain=".chess.com")
    return s


def get_xsrf(sess, username):
    useragent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36"
    for url in (f"https://www.chess.com/member/{username}", "https://www.chess.com/home"):
        try:
            r = sess.get(url, headers={"User-Agent": useragent, "Accept": "text/html"}, timeout=20)
        except Exception:
            continue
        m = re.search(r'"csrf":\{"token":"([^"]+)"', r.text)
        if m:
            return m.group(1)
    return None


def follow(sess, token, username="n1tr00"):
    url = f"https://www.chess.com/callback/member/track/{username}"
    headers = {
        "Accept": "application/json, text/plain, */*",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36",
        "Origin": "https://www.chess.com",
        "Referer": f"https://www.chess.com/member/{username}",
        "x-chesscom-csrf-token": token,
    }
    rsp = sess.post(url, headers=headers, timeout=20)
    return rsp.status_code, rsp.text


def check_follow(account_name, status, body):
    low = body.lower()
    if status == 200 and ("now following" in low or "already following" in low):
        print(f"{GREEN}{account_name}: followed")
        return True
    print(f"{RED}{account_name}: not followed ({status})")
    return False


def follow_one(acc, target):
    name = acc.get("username", "?")
    sess = parse_cookies(acc["cookies"])
    token = get_xsrf(sess, target)
    if not token:
        print(f"{RED}{name}: not followed (no csrf)")
        return False
    status, body = follow(sess, token, target)
    return check_follow(name, status, body)


def follow_loop(target, count, threads=5):
    accounts = load_cookies()[:count]
    with ThreadPoolExecutor(max_workers=threads) as pool:
        list(pool.map(lambda acc: follow_one(acc, target), accounts))


if __name__ == "__main__":
    target = input("enter name to follow: ").strip() or "n1tr00"
    count = int(input("how many followers: ").strip() or "1")
    threads = int(input("threads: ").strip() or "5")
    follow_loop(target, count, threads)
