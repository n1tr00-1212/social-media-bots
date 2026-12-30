import requests,random,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock
from urllib.parse import urlparse

cookie_file = Path(__file__).with_name("cookies.txt")
proxy_file = Path(__file__).with_name("proxies.txt")
print_lock = Lock()

def parse_cookie_line(line):
    line = line.strip()
    if not line or line.startswith('#'):
        return None
    
    if '.ROBLOSECURITY' in line:
        if '\t' in line:
            parts = line.split('\t')
            for i, part in enumerate(parts):
                if '.ROBLOSECURITY' in part:
                    if i + 1 < len(parts) and '=' not in part:
                        value = parts[i + 1].strip()
                        if value:
                            return value
                    else:
                        for item in part.split(';'):
                            if '.ROBLOSECURITY' in item:
                                _, _, val = item.partition('=')
                                if val:
                                    return val.strip()
        else:
            for item in line.split(';'):
                if '.ROBLOSECURITY' in item:
                    _, _, val = item.partition('=')
                    if val:
                        return val.strip()
    
    if line.startswith('_|WARNING'):
        return line
    
    return None

def parse_proxy(proxy_str):
    proxy_str = proxy_str.strip()
    if not proxy_str or proxy_str.startswith('#'):
        return None
    
    if proxy_str.startswith('ss://'):
        try:
            parts = proxy_str[5:].split('@')
            if len(parts) == 2:
                method_pass = parts[0].split(':')
                ip_port = parts[1].split(':')
                if len(method_pass) == 2 and len(ip_port) == 2:
                    return {'http': proxy_str, 'https': proxy_str}
        except:
            return None
    
    parsed = urlparse(proxy_str)
    if parsed.scheme in ['http', 'https', 'socks5', 'socks4']:
        if not parsed.hostname or not parsed.port:
            return None
        return {'http': proxy_str, 'https': proxy_str}
    
    if ':' in proxy_str and not proxy_str.startswith('/'):
        parts = proxy_str.split(':')
        if len(parts) == 2 and parts[1].isdigit():
            return {'http': f'http://{proxy_str}', 'https': f'http://{proxy_str}'}
    
    return None

def load_proxies():
    if not proxy_file.exists():
        return []
    proxies = []
    with open(proxy_file, 'r', encoding='utf-8') as f:
        for line in f:
            parsed = parse_proxy(line)
            if parsed:
                proxies.append(parsed)
    return proxies

def load_cookies():
    if not cookie_file.exists():
        raise FileNotFoundError(f"Create {cookie_file} with .ROBLOSECURITY cookies")
    
    cookies = []
    with open(cookie_file, 'r', encoding='utf-8') as f:
        for line in f:
            cookie = parse_cookie_line(line)
            if cookie:
                cookies.append(cookie)
    
    if not cookies:
        raise ValueError("No valid  cookies found")
    return cookies

def follow(session, user_id, proxy=None):
    headers = {"Accept": "application/json", "Origin": "https://www.roblox.com",
               "Referer": "https://www.roblox.com/",
               "User-Agent": "Mozilla/5.0 (iPhone; iPhone15,2; CPU iPhone OS 26.0 like Mac OS X) AppleWebKit/534.46 (KHTML, like Gecko) Mobile/9B176 ROBLOX iOS App 2.737.1581"}
    url = f"https://friends.roblox.com/v1/users/{user_id}/follow"
    
    for _ in range(2):
        try:
            response = session.post(url, headers=headers, proxies=proxy, timeout=10)
            if response.status_code == 403 and response.headers.get("x-csrf-token"):
                headers["x-csrf-token"] = response.headers["x-csrf-token"]
                response = session.post(url, headers=headers, proxies=proxy, timeout=10)
            with print_lock:
                if response.ok:
                    print(response.json())
                else:
                    print(f"Error: {response.status_code}")
            return response.ok
        except:
            return False

def get_user_id(session, value, proxy=None):
    if value.isdigit():
        return value
    response = session.post("https://users.roblox.com/v1/usernames/users",
                           json={"usernames": [value], "excludeBannedUsers": False},
                           proxies=proxy, timeout=10)
    response.raise_for_status()
    users = response.json().get("data", [])
    if not users:
        raise ValueError(f"User not found: {value}")
    return str(users[0]["id"])

def worker(cookie_value, user_id, proxy_list):
    session = requests.Session()
    session.cookies.set(".ROBLOSECURITY", cookie_value, domain=".roblox.com")
    proxy = random.choice(proxy_list) if proxy_list else None
    try:
        uid = get_user_id(session, user_id, proxy)
        follow(session, uid, proxy)
    except:
        pass

def main():
    cookies = load_cookies()
    proxies = load_proxies()
    target = input("user id or username ").strip()
    if not target:
        raise ValueError("Required")
    
    try:
        how_many = int(input("how many follow ").strip())
    except:
        how_many = len(cookies)
    
    print(f"loaded cookie{len(cookies)} {len(proxies)} proxies")
    
    with ThreadPoolExecutor(max_workers=50) as executor:
        futures = [executor.submit(worker, random.choice(cookies), target, proxies) for _ in range(how_many)]
        for future in as_completed(futures):
            try:
                future.result()
            except:
                pass

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"error {e}")
        sys.exit(1)