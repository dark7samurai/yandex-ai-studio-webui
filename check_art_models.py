#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_art_models.py — перебор имён моделей YandexART через API.

Показывает, какие модели доступны вашему каталогу:
  [OK]    — модель жива
  [FAIL]  — нет доступа/не существует

Запуск:
    python check_art_models.py                # полный перебор с генерацией (платно!)
    python check_art_models.py --skip-generate # перебор без сохранения картинок

Настройка:
    yandex_api_key.txt — API-ключ одной строкой (рядом со скриптом)
    folder_id.txt      — ID каталога одной строкой (рядом со скриптом)
                         или переменная окружения YC_FOLDER_ID
"""

import base64
import json
import os
import sys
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
SAVE_DIR = Path(__file__).parent / "results"
TIMEOUT = 120

# Варианты имён моделей для перебора (family/suffix)
MODEL_SUFFIXES = [
    # актуальное семейство Alice AI ART
    "aliceai-image-art-3.0",
    "aliceai-image-art",
    "aliceai-image-art-2.7",
    "aliceai-image-art-2.5-pro",
    "aliceai-image-art-2.5pro",
    "aliceai-image-art-2.5",
    "aliceai-image-art-2.1",
    "aliceai-image-art-2.0",
    "aliceai-image-art-1.5",
    "aliceai-image-art-1.0",
    # старое семейство yandex-art
    "yandex-art/latest",
    "yandex-art/3.0",
    "yandex-art/2.7",
    "yandex-art/2.5-pro",
    "yandex-art/2.5pro",
    "yandex-art/2.5",
    "yandex-art/2.1",
    "yandex-art/2.0",
    "yandex-art/1.5",
    "yandex-art/1.0",
]

TEST_PROMPT = "простой тестовый кот"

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


def check_model(session, api_key, folder_id, suffix, save_dir=None):
    model = f"art://{folder_id}/{suffix}"
    payload = {"model": model, "prompt": TEST_PROMPT}
    headers = {
        "Authorization": f"Api-Key {api_key}",
        "Content-Type": "application/json",
    }
    try:
        r = session.post(URL, json=payload, headers=headers, timeout=TIMEOUT)
    except requests.RequestException as e:
        print(f"[ERROR] {suffix} -> сеть: {e}")
        return "error"

    if r.status_code == 200:
        data = r.json()
        img_b64 = None
        lst = data.get("data")
        if isinstance(lst, list) and lst:
            img_b64 = lst[0].get("b64_json") or lst[0].get("image")
        if not img_b64:
            img_b64 = data.get("b64_json") or data.get("image")
        print(f"[OK    ] {suffix} -> HTTP 200")
        if img_b64 and save_dir is not None:
            try:
                img_bytes = base64.b64decode(img_b64)
                ext = ".png" if img_bytes[:4] == b"\x89PNG" else ".jpg"
                save_dir.mkdir(exist_ok=True)
                fname = save_dir / f"result_{suffix.replace('/', '_')}{ext}"
                fname.write_bytes(img_bytes)
                print(f"        Картинка сохранена: {fname} ({len(img_bytes)} байт)")
            except Exception as e:
                print(f"        Не удалось декодировать картинку: {e}")
        elif img_b64:
            print(f"        Картинка получена (--skip-generate: не сохраняем)")
        else:
            print(f"        Ответ: {json.dumps(data, ensure_ascii=False)[:300]}")
        return "ok"
    else:
        try:
            msg = r.json().get("message") or r.text[:200]
        except Exception:
            msg = r.text[:200]
        print(f"[FAIL  ] {suffix} -> HTTP {r.status_code}")
        print(f"        {msg}")
        return "fail"


def main():
    folder_id = load_folder_id()
    api_key = load_api_key()
    skip_generate = "--skip-generate" in sys.argv

    print(f"Проверяем {len(MODEL_SUFFIXES)} моделей в каталоге {folder_id}")
    print(f"URL: {URL}")
    print("=" * 70)

    alive = []
    session = requests.Session()
    for suffix in MODEL_SUFFIXES:
        result = check_model(
            session,
            api_key,
            folder_id,
            suffix,
            save_dir=SAVE_DIR if not skip_generate else None,
        )
        if result == "ok":
            alive.append(suffix)

    print("=" * 70)
    print("Живые модели:")
    for s in alive:
        print(f"  - {s}")
    if not alive:
        print("  (ни одной)")
    if skip_generate:
        print("\nРежим --skip-generate: перебор бесплатный, картинки не сохранялись.")
    else:
        print("\nВнимание: каждая [OK] модель сгенерировала платный запрос.")


if __name__ == "__main__":
    main()
