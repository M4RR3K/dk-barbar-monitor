
import os
import csv
import json
import math
import urllib.request
import urllib.parse
from pathlib import Path

# ==========================================
# SERVER
# ==========================================

WORLD = "https://skp11.divoke-kmene.sk"
MAP_URL = WORLD + "/map/village.txt"

# ==========================================
# MONITORING
# ==========================================

CENTER_X = 560
CENTER_Y = 557
RADIUS = 20

# ==========================================
# HRANICE UZEMI
# ==========================================

VLADKO_BORDER_X = 566
VLADKO_BORDER_Y = 557

KRONOS_BORDER_X = 564
KRONOS_BORDER_Y = 563

# ==========================================
# TELEGRAM
# ==========================================

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"].strip()

STATE_FILE = Path("villages.json")


def get_territory(x, y):

    # Horni hranice - Vladko
    if x >= VLADKO_BORDER_X and y == VLADKO_BORDER_Y:
        return "⚠️ Hranice - Vladko12345"

    # Spodni hranice - Kronos
    if x == KRONOS_BORDER_X and y >= KRONOS_BORDER_Y:
        return "⚠️ Hranice - Kronos291"

    # Uzemi Vladka
    if x >= VLADKO_BORDER_X and y < VLADKO_BORDER_Y:
        return "🔵 Predpokladane uzemi Vladko12345"

    # Uzemi Kronose
    if x < KRONOS_BORDER_X and y >= KRONOS_BORDER_Y:
        return "🟠 Predpokladane uzemi Kronos291"

    # Ostatni uzemi
    return "🟢 Predpokladane vlastni uzemi"


def send_telegram(message):

    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    data = urllib.parse.urlencode({
        "chat_id": CHAT_ID,
        "text": message,
        "disable_web_page_preview": "true"
    }).encode()

    with urllib.request.urlopen(
        url, data=data, timeout=30
    ) as response:

        result = json.load(response)

        if not result.get("ok"):
            raise RuntimeError(
                "Telegram notification failed"
            )


def get_villages():

    with urllib.request.urlopen(
        MAP_URL, timeout=60
    ) as response:

        data = response.read().decode("utf-8-sig")

        print(
            "Map data last modified:",
            response.headers.get("Last-Modified")
        )

    villages = {}

    for row in csv.reader(data.splitlines()):

        if len(row) < 6:
            raise ValueError("Invalid map data")

        village_id = row[0]

        x = int(row[2])
        y = int(row[3])
        owner = int(row[4])
        points = int(row[5])

        distance = math.hypot(
            x - CENTER_X,
            y - CENTER_Y
        )

        if distance <= RADIUS:

            villages[village_id] = {
                "x": x,
                "y": y,
                "owner": owner,
                "points": points,
                "distance": round(distance, 2)
            }

    if not villages:
        raise RuntimeError(
            "No villages found in monitored area"
        )

    return villages


def main():

    current = get_villages()

    notifications = 0

    print(f"Monitored villages: {len(current)}")

    if STATE_FILE.exists():

        previous = json.loads(
            STATE_FILE.read_text(encoding="utf-8")
        )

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

            territory = get_territory(
                village["x"],
                village["y"]
            )

            message = (
                f"🏰 {title}\n\n"
                f"📍 Souradnice: "
                f"{village['x']}|{village['y']}\n"
                f"⭐ Body: {village['points']}\n"
                f"📏 Vzdalenost: "
                f"{village['distance']} poli\n\n"
                f"{territory}\n\n"
                f"{WORLD}/game.php?"
                f"screen=info_village&id={village_id}"
            )

            send_telegram(message)

            notifications += 1

            print(
                f"Notification sent: "
                f"{village['x']}|{village['y']} "
                f"- {territory}"
            )

    else:

        count = sum(
            v["owner"] == 0
            for v in current.values()
        )

        send_telegram(
            "✅ DK Casual 11 - monitoring aktivovan\n\n"
            f"📍 Stred: {CENTER_X}|{CENTER_Y}\n"
            f"📏 Radius: {RADIUS} poli\n"
            f"🏰 Existujici barbarske vesnice: {count}\n\n"
            "🟢 Oznacovani uzemi aktivni\n"
            "🔵 Vladko12345\n"
            "🟠 Kronos291\n"
            "⚠️ Hranice jsou predpokladane"
        )

    STATE_FILE.write_text(
        json.dumps(current, indent=2),
        encoding="utf-8"
    )

    print(f"Notifications sent: {notifications}")
    print("Village state saved successfully")


if __name__ == "__main__":
    main()
