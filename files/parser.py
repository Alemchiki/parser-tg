#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=============================================================
  TELEGRAM LEAD PARSER  ·  мониторинг каналов и чатов
  Собирает упоминания и лиды по ключевым словам,
  пишет результат в leads.json для дашборда.
=============================================================

КАК ЗАПУСТИТЬ (один раз настроить):

1. Установи Python 3.10+   →  https://python.org
2. В терминале:   pip install telethon
3. Получи API-ключи (бесплатно):
      - зайди на  https://my.telegram.org
      - войди по своему номеру телефона
      - "API development tools" -> создай приложение
      - скопируй api_id (число) и api_hash (строка)
4. Впиши их ниже в блок CONFIG.
5. Перечисли каналы/чаты, которые хочешь мониторить.
6. Запусти:   python parser.py
      Первый раз Telegram пришлёт код в приложение — введи его.
7. Открой dashboard.html — он подхватит leads.json.

ВАЖНО: парсить можно только ОТКРЫТЫЕ каналы/чаты, на которые
ты подписан или можешь зайти. Это полностью легально — у Telegram
открытый API. Не используй для спама и сбора личных данных.
=============================================================
"""

import json
import re
import asyncio
from datetime import datetime, timedelta, timezone

from telethon import TelegramClient
from telethon.tl.types import PeerChannel

# ==================== CONFIG ====================
# --- твои ключи с my.telegram.org ---
API_ID = 1234567                      # <-- ВПИШИ своё число
API_HASH = "вставь_свой_api_hash"     # <-- ВПИШИ свою строку
SESSION_NAME = "lead_session"         # имя файла сессии (можно не трогать)

# --- какие каналы/чаты мониторим ---
# можно указывать @username, t.me/ссылку или числовой id
CHANNELS = [
    "@durov",            # пример — замени на нужные
    "https://t.me/example_chat",
    # "@ai_jobs",
    # "@freelance_kz",
]

# --- ключевые слова, по которым ищем лиды ---
# если в сообщении встретится любое из них — это потенциальный лид
KEYWORDS = [
    "ищу подрядчика", "нужен бот", "нужен чат-бот", "ищу разработчика",
    "посоветуйте кто делает", "кто настроит", "нужен человек",
    "автоворонк", "ии-ассистент", "ai ассистент", "нужна автоматизаци",
    "бюджет", "ищу специалиста", "ищу исполнителя", "кто может сделать",
]

# --- за сколько часов назад собирать сообщения ---
HOURS_BACK = 24

# --- сколько последних сообщений максимум читать в каждом канале ---
MAX_MESSAGES_PER_CHANNEL = 300

OUTPUT_FILE = "leads.json"
# ================================================


def is_lead(text: str) -> bool:
    """Проверяет, похоже ли сообщение на лид по ключевым словам."""
    if not text:
        return False
    low = text.lower()
    return any(kw.lower() in low for kw in KEYWORDS)


def matched_keywords(text: str):
    low = (text or "").lower()
    return [kw for kw in KEYWORDS if kw.lower() in low]


async def main():
    print("=" * 50)
    print(" TELEGRAM LEAD PARSER — старт")
    print("=" * 50)

    if API_ID == 1234567 or "вставь" in str(API_HASH):
        print("\n[!] Сначала впиши свои API_ID и API_HASH в блок CONFIG.")
        print("    Получить их: https://my.telegram.org\n")
        return

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.start()
    print("[+] Подключился к Telegram.\n")

    since = datetime.now(timezone.utc) - timedelta(hours=HOURS_BACK)

    all_messages = []
    leads = []
    channels_ok = 0

    for ch in CHANNELS:
        try:
            entity = await client.get_entity(ch)
            title = getattr(entity, "title", str(ch))
            print(f"[~] Читаю: {title} ...")
            count_here = 0

            async for msg in client.iter_messages(
                entity, limit=MAX_MESSAGES_PER_CHANNEL
            ):
                if msg.date < since:
                    break
                if not msg.message:
                    continue

                count_here += 1
                text = msg.message.strip()

                record = {
                    "channel": title,
                    "date": msg.date.astimezone().strftime("%Y-%m-%d %H:%M"),
                    "text": text,
                    "link": f"https://t.me/{getattr(entity, 'username', '')}/{msg.id}"
                    if getattr(entity, "username", None)
                    else "",
                    "is_lead": False,
                    "keywords": [],
                }

                all_messages.append(record)

                if is_lead(text):
                    record["is_lead"] = True
                    record["keywords"] = matched_keywords(text)
                    leads.append(record)

            print(f"    собрано сообщений: {count_here}")
            channels_ok += 1

        except Exception as e:
            print(f"[x] Не смог прочитать {ch}: {e}")

    await client.disconnect()

    # --- формируем сводку для дашборда ---
    result = {
        "generated_at": datetime.now().astimezone().strftime("%Y-%m-%d %H:%M"),
        "channels_monitored": channels_ok,
        "messages_collected": len(all_messages),
        "leads_count": len(leads),
        "leads": sorted(leads, key=lambda x: x["date"], reverse=True),
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print("\n" + "=" * 50)
    print(f" ГОТОВО")
    print(f"   каналов:    {channels_ok}")
    print(f"   сообщений:  {len(all_messages)}")
    print(f"   лидов:      {len(leads)}")
    print(f"   результат:  {OUTPUT_FILE}")
    print("=" * 50)
    print(" Теперь открой dashboard.html, чтобы увидеть лиды.")


if __name__ == "__main__":
    asyncio.run(main())
