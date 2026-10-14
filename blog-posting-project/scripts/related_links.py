#!/usr/bin/env python3
"""'함께 보면 좋은 글' 추천 목록을 출력한다(참고용). **고른 2편은 글 파일의 `▶ 함께 읽어보면 좋은 글`에 넣는다(WORKFLOW 복사용 글 전달 형식).**
발행된 내 글 중 관련 있는 글만 고른다.
사용:
  python scripts/related_links.py posts/xxx_naver.txt [--n 3]
  - 후보는 index/published.csv(실제 발행 글, 발행 제목·주소)와 articles.csv(분류·시리즈)를 잇는다.
    먼저 python scripts/sync_published.py 로 발행 목록을 갱신한다
- 선정 기준: 같은 시리즈 > 같은 분류 > 제목 겹침. 관련성이 낮으면 개수가 모자라도 억지로 채우지 않는다
- 시즌이 지난 이슈 글(이슈·시즌·물가)과 계산기 소개글은 같은 분류일 때만 고른다
"""
import argparse, csv, datetime, pathlib, re, sys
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


SINCE = datetime.date(2026, 9, 13)   # 임시 기준(RSS 50편 범위). 사용자 추측(2026-10-10): 블로그 초창기 글은 지금보다 품질이 낮을 수 있다. 품질을 검증한 것은 아니므로 9월 월간 조회수 상위(18위 안) 글은 예외로 허용한다
TOP_MONTHLY = 18


def pdate(x):
    m = re.match(r'(\d{4})\D+(\d{1,2})\D+(\d{1,2})', x or '')
    return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None


def pick(path, n, since=SINCE):
    me = file_key(pathlib.Path(path).name)
    d = parse(pathlib.Path(path).read_text(encoding='utf-8'))
    with ART.open(encoding='utf-8-sig') as f:
        arts = {file_key(r['file']): r for r in csv.DictReader(f)}
    with PUB.open(encoding='utf-8-sig') as f:
        pubs = list(csv.DictReader(f))
    top_old = set()
    mp = ROOT / 'index' / 'views_monthly.csv'
    if mp.exists():
        with mp.open(encoding='utf-8-sig') as f:
            top_old = {file_key(r['file']) for r in csv.DictReader(f) if int(r['rank']) <= TOP_MONTHLY}
    mine = arts.get(me, {})
    cat, ser = mine.get('category', ''), mine.get('series', '')
    tg = grams(d['title'] + ' ' + ' '.join(d['tags']))
    cands = []
    for p in pubs:
        a = arts.get(file_key(p.get('file', '')), {})
        if not a or file_key(a['file']) == me or a.get('published_url') == mine.get('published_url', '-'):
            continue
        d = pdate(p.get('date'))
        if since and (not d or d < since) and file_key(p.get('file', '')) not in top_old:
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
    ap.add_argument('--since', default=SINCE.isoformat(), help='이 날짜 이후 발행 글만(기본 2026-09-13). 전체는 --since 2000-01-01')
    a = ap.parse_args()
    if not PUB.exists():
        sys.exit('index/published.csv가 없습니다. 먼저 python scripts/sync_published.py 를 실행하세요.')
    items = pick(a.path, a.n, datetime.date.fromisoformat(a.since))
    if not items:
        sys.exit('관련 있는 발행 글이 없습니다. 이 글에는 블록을 넣지 않습니다.')
    b = block(items)
    print(b)


if __name__ == '__main__':
    main()
