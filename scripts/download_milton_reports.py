"""Collect fixed historical City of Lakeland notices for ASTRA.

Run from any directory. No API key required. No live disaster data.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://www.lakelandgov.net/news/posts/2024/october/'
REPORTS = [(10, 'update'), (11, 'update'), (12, 'update'), (14, 'restoration-update'), (17, 'restoration-update')]


def extract_article(html):
    soup = BeautifulSoup(html, 'html.parser')
    heading = next((h for h in soup.find_all('h1') if 'Hurricane Milton' in h.get_text(' ', strip=True)), None)
    if heading is None:
        raise ValueError('Expected hurricane report heading not found.')
    paragraphs = []
    for tag in heading.find_all_next(['p', 'li', 'h2', 'h3']):
        text = tag.get_text(' ', strip=True)
        if not text or text == '* * *':
            continue
        if text.lower().startswith(('contact', 'about lakeland', 'posted by communications')):
            break
        paragraphs.append(text)
    article = '\n\n'.join(paragraphs)
    if len(article) < 500 or 'flood' not in article.lower():
        raise ValueError('Article extraction incomplete; check source page.')
    return heading.get_text(' ', strip=True), article


def main():
    records = []
    for i, (day, kind) in enumerate(REPORTS, 1):
        url = BASE + f'public-notice-city-of-lakeland-hurricane-milton-{kind}-october-{day}-2024/'
        response = requests.get(url, timeout=30, headers={'User-Agent': 'ASTRA educational historical report collector/1.0'})
        response.raise_for_status()
        title, article = extract_article(response.text)
        records.append({'id': f'MIL-{i:02d}', 'publisher': 'City of Lakeland', 'date': f'2024-10-{day:02d}', 'title': title, 'url': url, 'text': article, 'text_type': 'source_article_text', 'sha256': hashlib.sha256(article.encode()).hexdigest(), 'retrieved_utc': datetime.now(timezone.utc).isoformat()})
        print(f'{records[-1]["id"]}: {len(article.split())} words | {title}')
    output = ROOT / 'data' / 'milton_reports.json'
    output.parent.mkdir(exist_ok=True)
    temp = output.with_suffix('.tmp')
    temp.write_text(json.dumps(records, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temp.replace(output)
    print(f'\nSaved {len(records)} historical reports to {output}')


if __name__ == '__main__':
    main()
