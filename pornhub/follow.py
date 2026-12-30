import requests,json,re
from concurrent.futures import ThreadPoolExecutor



def parse_proxy(line):
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    if "://" in line:
        return line
    parts = line.split(":")
    if len(parts) == 2:
        return f"http://{parts[0]}:{parts[1]}"
    elif len(parts) == 4:
        if parts[1].isdigit():
            return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
        else:
            return f"http://{parts[0]}:{parts[1]}@{parts[2]}:{parts[3]}"
    return f"http://{line}"


def load_proxies(path="proxies.txt"):
    proxies = []
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                p = parse_proxy(line)
                if p:
                    proxies.append(p)
    except FileNotFoundError:
        return []
    return proxies


def load_tokens(filepath="tokens.txt"):
    tokens = []
    with open(filepath, "r") as f:
        for line in f:
            if line.strip():
                tokens.append(json.loads(line))
    return tokens


def get_user_id(name):
    name = name.strip()
    if name.isdigit():
        return name
    for gay in ["model", "users", "pornstar", "channels"]:
        r = requests.get(f"https://www.pornhub.com/{gay}/{name}", headers={"User-Agent": "Mozilla/5.0"})
        for pattern in [r'subscribe_add_json\?id=(\d+)', r'"userid"\s*:\s*(\d+)', r'data-userid="(\d+)"']:
            m = re.search(pattern, r.text)
            if m:
                return m.group(1)


def follow(user_id, data, proxy=None):
    url = "https://www.pornhub.com/user/subscribe_add_json"

    headers = {
        "Host": "www.pornhub.com",
        "Connection": "keep-alive",
        "sec-ch-ua-full-version-list": "\"Chromium\";v=\"154.0.8037.95\", \"Google Chrome\";v=\"154.0.8037.95\", \"Not A(Brand\";v=\"99.0.0.0\"",
        "sec-ch-ua-platform": "\"Windows\"",
        "sec-ch-ua": "\"Chromium\";v=\"154\", \"Google Chrome\";v=\"154\", \"Not A(Brand\";v=\"99\"",
        "sec-ch-ua-model": "\"\"",
        "sec-ch-ua-mobile": "?0",
        "sec-ch-ua-arch": "\"x86\"",
        "X-Requested-With": "XMLHttpRequest",
        "sec-ch-ua-full-version": "\"154.0.8037.95\"",
        "User-Agent": data.get("user_agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"),
        "__m": "3832782921",
        "sec-ch-ua-platform-version": "\"19.0.0\"",
        "Accept": "*/*",
        "Origin": "https://www.pornhub.com",
        "Sec-Fetch-Site": "same-origin",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Dest": "empty",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "fi-FI,fi;q=0.9,en-US;q=0.8,en;q=0.7",
    }

    proxies = {"http": proxy, "https": proxy} if proxy else None

    try:
        rsp = requests.post(url, headers=headers, params={"id": user_id, "token": data["token"]}, cookies=data["cookies"], proxies=proxies, timeout=15)
    except Exception:
        rsp = requests.post(url, headers=headers, params={"id": user_id, "token": data["token"]}, cookies=data["cookies"], timeout=15)

    return rsp.json()


if __name__ == "__main__":
    user_id = get_user_id(input("enter username to follow "))
    count = int(input(" how many followers "))

    tokens = load_tokens()
    proxies = load_proxies()

    def task(i, data):
        proxy = proxies[i % len(proxies)] if proxies else None
        res = follow(user_id, data, proxy)
        if res.get("success") == "PASS":
            print("followed")
        else:
            print("failed")

    with ThreadPoolExecutor(max_workers=67) as executor:
        for i, data in enumerate(tokens[:count]):
            executor.submit(task, i, data)
