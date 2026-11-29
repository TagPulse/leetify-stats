import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

BASE_URL = "https://api-public.cs-prod.leetify.com"
RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_ATTEMPTS = 5
DATA_DIR = Path("data")


def get(path, params):
    key = os.environ.get("LEETIFY_API_KEY")
    if not key:
        sys.exit("Не задано змінну середовища LEETIFY_API_KEY")
    url = f"{BASE_URL}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"_leetify_key": key})

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")
            if e.code in (401, 403):
                sys.exit(f"HTTP {e.code} для {path}: невірний або неактивний ключ. {body}")
            if e.code in RETRY_STATUSES and attempt < MAX_ATTEMPTS:
                retry_after = e.headers.get("Retry-After", "")
                wait = int(retry_after) if retry_after.isdigit() else 5 * 2 ** attempt
                print(f"HTTP {e.code} для {path}, спроба {attempt}/{MAX_ATTEMPTS}, пауза {wait} с")
                time.sleep(wait)
                continue
            sys.exit(f"HTTP {e.code} для {path}: {body}")
        except urllib.error.URLError as e:
            if attempt < MAX_ATTEMPTS:
                wait = 5 * 2 ** attempt
                print(f"Мережева помилка для {path}: {e.reason}, пауза {wait} с")
                time.sleep(wait)
                continue
            sys.exit(f"Мережева помилка для {path}: {e.reason}")


def save(name, data):
    DATA_DIR.mkdir(exist_ok=True)
    with open(DATA_DIR / name, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")


def main():
    steam_id = os.environ.get("STEAM64_ID")
    if not steam_id:
        sys.exit("Не задано змінну середовища STEAM64_ID")
    params = {"steam64_id": steam_id}

    profile = get("/v3/profile", params)
    save("profile.json", profile)

    matches = get("/v3/profile/matches", params)
    save("matches.json", matches)

    count = len(matches) if isinstance(matches, list) else "?"
    print(f"Готово. Профіль збережено, матчів: {count}")


if __name__ == "__main__":
    main()
