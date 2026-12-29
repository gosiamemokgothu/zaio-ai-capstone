"""Build a single local vector index from the private PDF and public ZAIO pages."""
import json
import re
import time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
import faiss
import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader

ROOT = 'https://www.zaio.io'
DB = Path('data/index')


def clean_page(body, url):
    soup = BeautifulSoup(body, 'html.parser')
    links = []
    for a in soup.select('a[href]'):
        link = urlsplit(urljoin(url, a['href']))
        if link.netloc == 'www.zaio.io' and link.scheme == 'https' and re.fullmatch(
                r'/(?:programmes(?:/[a-z0-9-]+)?|about|bootcamps|schools/[a-z-]+)', link.path):
            links.append(ROOT + link.path)
    main = soup.main or soup.body or soup
    for node in main.select('nav,header,footer,script,style,svg,form,noscript,button,main,[hidden],[aria-hidden=true]'):
        node.decompose()
    if url == ROOT + "/programmes":
        titles = [h.get_text(" ", strip=True) for h in main.select("h2,h3") if "?" not in h.get_text()]
        if titles:
            catalogue = "ZAIO offers these courses and programmes: " + ", ".join(dict.fromkeys(titles)) + "."
            main.insert(0, catalogue)
    return ' '.join(main.stripped_strings), links


def crawl(limit=18):
    queue = [ROOT + '/', ROOT + '/programmes']
    seen = set()
    with httpx.Client(timeout=25, headers={'User-Agent':'ZaioStudentProject/1.0'}) as client:
        while queue and len(seen) < limit:
            url = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            try:
                response = client.get(url)
                response.raise_for_status()
                text, links = clean_page(response.text, url)
                queue.extend(links)
                if len(text) > 100:
                    print(url, len(text), flush=True)
                    yield 'Website', url, text
            except httpx.HTTPError as error:
                print('Skipped', url, error)
            time.sleep(0.5)


def handbook():
    for page, obj in enumerate(PdfReader('data/handbook.pdf').pages, 1):
        text = ' '.join(obj.extract_text().split())
        # Exclude meeting credentials, invitation links and account setup details.
        text = re.sub(r'https?://\S+|(?:Meeting ID|Passcode):\s*[\d ]+', '', text, flags=re.I)
        text = re.sub(r'^\d \d ', '', text)
        yield 'Handbook', page, text


def chunks(text, size=105, overlap=22):
    words = text.split()
    for start in range(0, len(words), size-overlap):
        yield ' '.join(words[start:start+size])
        if start + size >= len(words):
            break


def records(documents):
    rows = []
    for kind, ref, text in documents:
        for chunk in chunks(text):
            rows.append(dict(source=kind, page=ref if kind=='Handbook' else None,
                             url=ref if kind=='Website' else None, text=chunk))
    if {r['source'] for r in rows} != {'Handbook','Website'}:
        raise ValueError('Both sources must contain readable text. Check PDF and internet.')
    return rows


def build(rows):
    from vectors import Encoder
    DB.mkdir(parents=True, exist_ok=True)
    vectors = Encoder().encode([r['text'] for r in rows])
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    faiss.write_index(index, str(DB/'vectors.faiss'))
    (DB/'chunks.json').write_text(json.dumps(rows), encoding='utf8')
    print('Indexed', len(rows), 'chunks')


if __name__ == '__main__':
    build(records([*handbook(), *crawl()]))
