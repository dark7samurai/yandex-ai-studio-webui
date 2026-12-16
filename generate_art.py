#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_art.py — генерация одной картинки через YandexART API (aliceai-image-art-3.0).

Использование:
    python generate_art.py "промпт" [размер]
Пример:
    python generate_art.py "кот в космосе, неоновый свет" 1280x768

Настройка:
    yandex_api_key.txt — API-ключ одной строкой (рядом со скриптом)
    folder_id.txt      — ID каталога одной строкой (рядом со скриптом)
                         или переменная окружения YC_FOLDER_ID
Результат: results/art_YYYYMMDD_HHMMSS.jpg

Стоимость: 1 генерация по тарифу YandexART (см. цены Yandex Cloud).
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
DEFAULT_SIZE = "1024x1024"
OUT_DIR = Path(__file__).parent / "results"
TIMEOUT = 120

# =====================================================


def load_api_key():
    key = os.environ.get("YC_API_KEY")
    if key:
        return key.strip().lstrip("\ufeff").strip()
    if KEY_FILE.exists():
        # устойчиво к UTF-8 BOM, пробелам и переносам строк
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


def get_prompt_and_size():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if len(args) >= 1:
        prompt = args[0]
        size = args[1] if len(args) >= 2 else DEFAULT_SIZE
        return prompt, size
    print("Нет промпта!")
    print('Использование: python generate_art.py "твой промпт" [размер]')
    sys.exit(1)


def save_image(img_b64, out_dir):
    img_bytes = base64.b64decode(img_b64)
    ext = ".png" if img_bytes[:4] == b"\x89PNG" else ".jpg"
    out_dir.mkdir(exist_ok=True)
    fname = out_dir / f"art_{time.strftime('%Y%m%d_%H%M%S')}{ext}"
    fname.write_bytes(img_bytes)
    return fname, len(img_bytes)


def main():
    folder_id = load_folder_id()
    api_key = load_api_key()
    prompt, size = get_prompt_and_size()

    print(f"Модель: {MODEL_SUFFIX}")
    print(f"Размер: {size}")
    short = prompt if len(prompt) <= 120 else prompt[:120] + "..."
    print(f"Промпт: {short}")
    print("Старт генерации...")

    payload = {
        "model": f"art://{folder_id}/{MODEL_SUFFIX}",
        "prompt": prompt,
        "size": size,
    }
    headers = {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }

    try:
        r = requests.post(URL, json=payload, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f"СЕТЕВАЯ ОШИБКА: {e}")
        sys.exit(1)

    if r.status_code != 200:
        try:
            msg = r.json().get("message") or r.text[:300]
        except Exception:
            msg = r.text[:300]
        print(f"ОШИБКА API (HTTP {r.status_code}): {msg}")
        sys.exit(1)

    data = r.json()
    img_b64 = None
    lst = data.get("data")
    if isinstance(lst, list) and lst:
        img_b64 = lst[0].get("b64_json") or lst[0].get("image")
    if not img_b64:
        img_b64 = data.get("b64_json") or data.get("image")

    if not img_b64:
        print("API вернул 200, но картинки в ответе нет")
        sys.exit(1)

    fname, nbytes = save_image(img_b64, OUT_DIR)
    print(f"ГОТОВО! Картинка: {fname} ({nbytes} байт)")


if __name__ == "__main__":
    main()
