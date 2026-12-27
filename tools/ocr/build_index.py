#!/usr/bin/env python3
"""Build the published index from the preserved baseline and local OCR updates."""
import collections
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'tools' / 'ocr' / 'data'
BASE_REV = 'bc0a3d0'
OUTPUT = ROOT / 'search-index.json'


def display_text(text):
    return text.replace('什麼', '甚麼').replace('裡', '裏').replace('借著', '藉著').replace('借着', '藉著').replace('藉着', '藉著')


def build():
    baseline = json.loads(subprocess.check_output(['git', '-C', str(ROOT), 'show', BASE_REV + ':search-index.json'], text=True, encoding='utf-8'))['t']
    cards = {p.name: sorted(p.glob('*.webp')) for p in (ROOT / 'cards').iterdir() if p.is_dir()}
    ocr_keys = {p.stem for p in DATA.glob('*.json')}
    missing = set(cards) - (set(baseline) | ocr_keys)
    if missing:
        raise ValueError('圖卡課程缺少文字來源：' + str(missing))
    unknown = (set(baseline) | ocr_keys) - set(cards)
    if unknown:
        raise ValueError('OCR 課程沒有對應圖卡：' + str(unknown))
    result = {}
    for key, files in sorted(cards.items()):
        expected = [f'{i:02}.webp' for i in range(1, len(files) + 1)]
        if not files or [p.name for p in files] != expected:
            raise ValueError(f'{key} 圖卡缺頁或檔名不連續')
        ocr = DATA / (key + '.json')
        if ocr.exists():
            source = json.loads(ocr.read_text(encoding='utf-8'))
            keys = [f'{key}/{i:02}' for i in range(1, len(files) + 1)]
            if set(source) != set(keys):
                raise ValueError(f'{key} OCR 頁數不符')
            pages = [re.sub(r'\s+', ' ', source[k]).strip() for k in keys]
            firsts = collections.Counter(p.split(' ')[0] for p in pages if p)
            if firsts:
                header, count = firsts.most_common(1)[0]
                if count >= max(3, len(pages) * 0.6):
                    pages = [p[len(header):].strip() if p.startswith(header + ' ') else p for p in pages]
        else:
            pages = baseline[key]
        if len(pages) != len(files) or any(not isinstance(p, str) or not p.strip() for p in pages):
            raise ValueError(f'{key} 索引缺頁或文字為空')
        result[key] = [display_text(p) for p in pages]
    output = {'v': 1, 'note': '圖卡 OCR 內文；t[key][頁-1]，顯示用字已統一', 't': result}
    OUTPUT.write_text(json.dumps(output, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print(f'課程 {len(result)}，頁數 {sum(map(len, result.values()))}，缺頁 0')


if __name__ == '__main__':
    build()
