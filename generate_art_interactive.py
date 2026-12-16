#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_art_interactive.py — интерактивная генерация YandexART без копирования команд.

Запуск:  python generate_art_interactive.py
Потом: вводишь промпт → Enter → размер (Enter = 768x1280) → Enter.
После генерации можно сразу ввести следующий промпт. Пустая строка или "q" — выход.

Настройка:
    yandex_api_key.txt — API-ключ одной строкой (рядом со скриптом)
    folder_id.txt      — ID каталога одной строкой (рядом со скриптом)
                         или переменная окружения YC_FOLDER_ID
"""

import base64
import os
import sys
import time
from pathlib import Path

try:
    import requests
except ImportError:
    print("Нет библиотеки requests. Установи: python -m pip install requests")
    sys.exit(1)

# ===================== НАСТРОЙКИ =====================

KEY_FILE = Path(__file__).parent / "yandex_api_key.txt"
FOLDER_FILE = Path(__file__).parent / "folder_id.txt"
URL = "https://ai.api.cloud.yandex.net/v1/images/generations"
MODEL_SUFFIX = "aliceai-image-art-3.0"
DEFAULT_SIZE = "768x1280"
OUT_DIR = Path(__file__).parent / "results"
TIMEOUT = 120

# =====================================================


def load_api_key():
    key = os.environ.get("YC_API_KEY")
    if key:
        return key.strip().lstrip("\ufeff").strip()
    if KEY_FILE.exists():
        raw = KEY_FILE.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        return raw.decode("utf-8", errors="ignore").strip().strip("\ufeff").strip()
    print("Нет ключа! Создай файл yandex_api_key.txt с ключом одной строкой.")
    sys.exit(1)


def load_folder_id():
    fid = os.environ.get("YC_FOLDER_ID")
    if fid:
        return fid.strip()
    if FOLDER_FILE.exists():
        raw = FOLDER_FILE.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        return raw.decode("utf-8", errors="ignore").strip().strip("\ufeff").strip()
    print("Не задан folder_id! Создай файл folder_id.txt (ID каталога, начинается с b1g)")
    print("или задай переменную окружения YC_FOLDER_ID.")
    sys.exit(1)


def generate(prompt, size, folder_id, api_key):
    payload = {
        "model": f"art://{folder_id}/{MODEL_SUFFIX}",
        "prompt": prompt,
        "size": size,
    }
    headers = {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }
    r = requests.post(URL, json=payload, headers=headers, timeout=TIMEOUT)
    if r.status_code != 200:
        try:
            msg = r.json().get("message") or r.text[:300]
        except Exception:
            msg = r.text[:300]
        return None, f"HTTP {r.status_code}: {msg}"
    data = r.json()
    img_b64 = None
    lst = data.get("data")
    if isinstance(lst, list) and lst:
        img_b64 = lst[0].get("b64_json") or lst[0].get("image")
    if not img_b64:
        img_b64 = data.get("b64_json") or data.get("image")
    if not img_b64:
        return None, "API вернул 200 без картинки"
    img_bytes = base64.b64decode(img_b64)
    ext = ".png" if img_bytes[:4] == b"\x89PNG" else ".jpg"
    OUT_DIR.mkdir(exist_ok=True)
    fname = OUT_DIR / f"art_{time.strftime('%Y%m%d_%H%M%S')}{ext}"
    fname.write_bytes(img_bytes)
    return fname, None


def main():
    folder_id = load_folder_id()
    api_key = load_api_key()
    print("=" * 60)
    print(f" YandexART генератор ({MODEL_SUFFIX}, оплата за генерацию)")
    print(f" По умолчанию размер: {DEFAULT_SIZE}")
    print(" Пустая строка или q — выход")
    print("=" * 60)
    while True:
        try:
            prompt = input("\nПромпт: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nВыход.")
            break
        if not prompt or prompt.lower() in ("q", "quit", "exit"):
            print("Выход.")
            break
        size = input(f"Размер (Enter = {DEFAULT_SIZE}): ").strip() or DEFAULT_SIZE
        print("Генерация...")
        fname, err = generate(prompt, size, folder_id, api_key)
        if err:
            print(f"ОШИБКА: {err}")
        else:
            print(f"ГОТОВО! {fname}")


if __name__ == "__main__":
    main()
