#!/usr/bin/env python3
"""글 끝에 붙일 '▶ 함께 보면 좋은 글' 블록을 만든다. 발행된 내 글 중 관련 있는 글만 고른다.
사용:
  python scripts/related_links.py posts/xxx_naver.txt [--n 3] [--write]
  - 기본은 블록을 출력만 한다. --write면 글의 [태그] 바로 앞(참고 자료 다음)에 넣거나 기존 블록을 바꾼다
  - 후보는 index/published.csv(실제 발행 글, 발행 제목·주소)와 articles.csv(분류·시리즈)를 잇는다.
    먼저 python scripts/sync_published.py 로 발행 목록을 갱신한다
- 선정 기준: 같은 시리즈 > 같은 분류 > 제목 겹침. 관련성이 낮으면 개수가 모자라도 억지로 채우지 않는다
- 시즌이 지난 이슈 글(이슈·시즌·물가)과 계산기 소개글은 같은 분류일 때만 고른다
"""
import argparse, csv, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import file_key, parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / 'index' / 'published.csv'
ART = ROOT / 'index' / 'articles.csv'
HEAD = '▶ 함께 보면 좋은 글'
NARROW = {'이슈·시즌·물가', '계산기 소개글'}
STOP = {'이유', '확인', '정리', '방법', '총정리', '기준', '경우', '가지', '이것', '사실', '정말', '얼마나'}


def grams(t):
    t = re.sub(r'[\s\W_\d]+', '', t or '')
    return {t[i:i + 2] for i in range(len(t) - 1)} - STOP


def pick(path, n):
    me = file_key(pathlib.Path(path).name)
    d = parse(pathlib.Path(path).read_text(encoding='utf-8'))
    with ART.open(encoding='utf-8-sig') as f:
        arts = {file_key(r['file']): r for r in csv.DictReader(f)}
    with PUB.open(encoding='utf-8-sig') as f:
        pubs = list(csv.DictReader(f))
    mine = arts.get(me, {})
    cat, ser = mine.get('category', ''), mine.get('series', '')
    tg = grams(d['title'] + ' ' + ' '.join(d['tags']))
    cands = []
    for p in pubs:
        a = arts.get(file_key(p.get('file', '')), {})
        if not a or file_key(a['file']) == me or a.get('published_url') == mine.get('published_url', '-'):
            continue
        if a.get('category') in NARROW and a.get('category') != cat:
            continue
        s = (3 if ser and a.get('series') == ser else 0) + (2 if cat and a.get('category') == cat else 0)
        s += len(tg & grams(p['title'] + ' ' + a.get('title', ''))) * 0.5
        if s >= 1.5:   # 관련성 최소 기준: 같은 분류이거나 제목이 충분히 겹침
            cands.append((s, p))
    cands.sort(key=lambda x: (-x[0], x[1]['date']))
    return [p for _, p in cands[:n]]


def block(items):
    return HEAD + '\n\n' + '\n\n'.join(f"{p['title']}\n{p['url']}" for p in items) + '\n'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path')
    ap.add_argument('--n', type=int, default=3)
    ap.add_argument('--write', action='store_true')
    a = ap.parse_args()
    if not PUB.exists():
        sys.exit('index/published.csv가 없습니다. 먼저 python scripts/sync_published.py 를 실행하세요.')
    items = pick(a.path, a.n)
    if not items:
        sys.exit('관련 있는 발행 글이 없습니다. 이 글에는 블록을 넣지 않습니다.')
    b = block(items)
    print(b)
    if a.write:
        p = pathlib.Path(a.path)
        text = p.read_text(encoding='utf-8')
        text = re.sub(r'\n*' + re.escape(HEAD) + r'.*?(?=\n\[태그\])', '', text, flags=re.S)  # 기존 블록 제거
        i = text.find('[태그]')
        if i < 0:
            sys.exit('[태그] 마커가 없어 넣을 위치를 찾지 못했습니다.')
        text = text[:i].rstrip('\n') + '\n\n\n' + b + '\n\n' + text[i:]
        p.write_text(text, encoding='utf-8')
        print(f'→ {p.name}에 넣었습니다 ([태그] 앞)')


if __name__ == '__main__':
    main()
