"""Collect Technical City aggregate scores only for confirmed model page titles."""
import html
import json
import re
import sys
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.catalog import catalog_by_category


def model_name(component):
    name = component.name
    if component.category == 'cpu':
        match = re.search(r'\b(?:Ryzen\s+[3579]\s+\w+|Core\s+(?:Ultra\s+[579]\s+\w+|i[3579]-\w+))', name, re.I)
    else:
        match = re.search(r'\b(?:RTX\s+\d+\s*(?:Ti\s+SUPER|SUPER|Ti)?|GTX\s+\d+\s*(?:SUPER|Ti)?|RX\s+\d+\s*(?:XTX|XT|GRE)?|Arc\s+[AB]\d+)', name, re.I)
    if not match:
        return None
    text = re.sub(r'\s+', ' ', match.group(0)).strip()
    if component.category == 'gpu':
        if text.upper().startswith(('RTX', 'GTX')):
            text = 'GeForce ' + text
        elif text.upper().startswith('RX'):
            text = 'Radeon ' + text
        if text.upper() in ('GEFORCE RTX 5060 TI', 'RADEON RX 9060 XT', 'GEFORCE RTX 3050'):
            memory = component.specifications.get('vram_gb')
            if memory not in (8, 16):
                return None
            text += f' {memory} GB'
    return text


def main():
    cache, result = {}, {}
    catalog = catalog_by_category()
    for category in ('cpu', 'gpu'):
        for item in catalog[category]:
            model = model_name(item)
            if not model:
                continue
            if (category, model) not in cache:
                url = 'https://technical.city/ru/' + ('cpu/' if category == 'cpu' else 'video/') + model.replace(' ', '-')
                try:
                    with urlopen(Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=12) as response:
                        page = response.read().decode('utf-8', errors='replace')
                        final_url = response.geturl()
                    title = re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S | re.I)
                    heading = html.unescape(re.sub('<[^>]+>', '', title.group(1))).strip() if title else ''
                    section = page.split('Комбинированная оценка в синтетических бенчмарках', 1)
                    rating = re.search(r'<em class="avarage">\s*([\d.]+)', section[1]) if len(section) > 1 else None
                    # Exact title prefix prevents redirects to another model.
                    cache[(category, model)] = {'score': float(rating.group(1)), 'url': final_url, 'model': model} if rating and heading.lower().startswith((model + ':').lower()) else None
                except (HTTPError, URLError, TimeoutError):
                    cache[(category, model)] = None
                time.sleep(0.15)
            if cache[(category, model)]:
                result[item.id] = {**cache[(category, model)], 'catalog_name': item.name}
    destination = Path(__file__).resolve().parents[1] / 'app' / 'performance_scores.json'
    destination.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Scores:', len(result), 'of', len(catalog['cpu']) + len(catalog['gpu']))
    print('Missing:', [item.name for category in ('cpu', 'gpu') for item in catalog[category] if item.id not in result])


if __name__ == '__main__':
    main()
