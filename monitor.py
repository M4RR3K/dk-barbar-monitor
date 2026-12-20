
import os
import csv
import json
import math
import urllib.request
import urllib.parse
from pathlib import Path

WORLD = "https://skp11.divoke-kmene.sk"
MAP_URL = WORLD + "/map/village.txt"

CENTER_X = 560
CENTER_Y = 557
RADIUS = 20

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()

STATE_FILE = Path("villages.json")


def send_telegram(message):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message,
        "disable_web_page_preview": "true"
    }).encode()

    with urllib.request.urlopen(url, data=data, timeout=30) as response:
        result = json.load(response)
        if not result.get("ok"):
            raise RuntimeError("Telegram notification failed")


def get_villages():
    with urllib.request.urlopen(MAP_URL, timeout=60) as response:
        data = response.read().decode("utf-8-sig")

    villages = {}

    for row in csv.reader(data.splitlines()):
        if len(row) < 6:
            raise ValueError("Invalid map data")

        village_id = row[0]
        x = int(row[2])
        y = int(row[3])
        owner = int(row[4])
        points = int(row[5])

        distance = math.hypot(x - CENTER_X, y - CENTER_Y)

        if distance <= RADIUS:
            villages[village_id] = {
                "x": x,
                "y": y,
                "owner": owner,
                "points": points,
                "distance": round(distance, 2)
            }

    if not villages:
        raise RuntimeError("No villages found in monitored area")

    return villages


def main():
    current = get_villages()

    if STATE_FILE.exists():
        previous = json.loads(STATE_FILE.read_text())

        for village_id, village in current.items():
            if village["owner"] != 0:
                continue

            old = previous.get(village_id)

            if old is None:
                title = "Nova barbarska vesnice!"
            elif old["owner"] != 0:
                title = "Vesnice se zmenila na barbarskou!"
            else:
                continue

            message = (
                f"🏰 {title}\n\n"
                f"📍 Souradnice: {village['x']}|{village['y']}\n"
                f"⭐ Body: {village['points']}\n"
                f"📏 Vzdalenost: {village['distance']} poli\n\n"
                f"{WORLD}/game.php?screen=info_village&id={village_id}"
            )

            send_telegram(message)

    else:
        count = sum(v["owner"] == 0 for v in current.values())

        send_telegram(
            "✅ DK Casual 11 - monitoring aktivovan\n\n"
            "📍 Stred: 560|557\n"
            "📏 Radius: 20 poli\n"
            f"🏰 Existujici barbarske vesnice: {count}"
        )

    STATE_FILE.write_text(
        json.dumps(current, indent=2),
        encoding="utf-8"
    )


if __name__ == "__main__":
    main()
