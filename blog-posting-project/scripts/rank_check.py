#!/usr/bin/env python3
"""내 블로그 글이 키워드별 블로그 검색 상위 100위 안에 있는지 확인하고 index/rank_history.csv에 날짜별로 쌓는다.
블로그 성장 추적과 '다음 주제 확장'(keyword_research.py --from-ranked)의 출발점.

사용:
  python scripts/rank_check.py 키워드1 키워드2 ...      지정 키워드만
  python scripts/rank_check.py --published [--tags 2]   발행된 글마다 태그 앞 N개(기본 2)를 대상 키워드로
  python scripts/rank_check.py --report                 기록 요약(최근 상태와 지난 기록 대비 변화)
- 블로그 검색 API(정확도순, 상위 100개) 기준이다. 실제 검색 화면(스마트블록·AI 브리핑·인기글) 순위와 다를 수 있다(추정).
  "상위권에 들어 있는가, 오르는가 내리는가"를 보는 지표로 쓴다
- 같은 날 같은 키워드는 다시 조회하지 않는다. 주 1회 정도 실행을 권장
- posts/ 파일의 태그는 발행본과 다를 수 있다(발행 때 바꾼 경우). 중요한 글은 사용자에게 실제 키워드를 받아 지정 키워드로 확인
"""
import argparse, csv, datetime, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api
from common import file_key, parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
RANK = ROOT / 'index' / 'rank_history.csv'
ART = ROOT / 'index' / 'articles.csv'
BLOG_ID = 'hym980610'
COLS = ['date', 'keyword', 'rank', 'url', 'expected_url', 'total']


def check(keyword):
    res = naver_api.hub_request('GET', '/search/v1/blog', query={'query': keyword, 'display': 100, 'start': 1,
                                                                   'sort': 'sim', 'format': 'json'})
    for i, it in enumerate(res.get('items', []), 1):
        if BLOG_ID in it.get('bloggerlink', '') + it.get('link', ''):
            return i, it.get('link', '').split('?')[0], res.get('total', 0)
    return '-', '', res.get('total', 0)


def published_targets(n_tags):
    posts = {file_key(p.name): p for p in (ROOT / 'posts').glob('*.txt')}
    out = []
    with ART.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not r.get('published_url'):
                continue
            p = posts.get(file_key(r['file']))
            if not p:
                continue
            tags = [t.lstrip('#') for t in parse(p.read_text(encoding='utf-8'))['tags']][:n_tags]
            out += [(t, r['published_url']) for t in tags if t]
    return list(dict.fromkeys(out))


def load():
    if not RANK.exists():
        return []
    with RANK.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def report(rows):
    by = {}
    for r in rows:
        by.setdefault(r['keyword'], []).append(r)
    top10 = top30 = top100 = 0
    lines = []
    for k, hist in by.items():
        hist.sort(key=lambda r: r['date'])
        cur = hist[-1]['rank']
        prev = hist[-2]['rank'] if len(hist) > 1 else ''
        if str(cur).isdigit():
            c = int(cur)
            top10 += c <= 10
            top30 += c <= 30
            top100 += 1
            move = ''
            if str(prev).isdigit():
                d = int(prev) - c
                move = f' ({"+" if d > 0 else ""}{d})' if d else ' (=)'
            elif prev == '-':
                move = ' (신규 진입)'
            lines.append((c, f'  {c:>3}위{move} | {k} | {hist[-1]["url"]}'))
        elif str(prev).isdigit():
            lines.append((999, f'    -  (이탈, 지난 {prev}위) | {k}'))
    print(f'키워드 {len(by)}개 · 상위 10위 {top10} · 30위 {top30} · 100위 {top100} (최근 조회 기준)')
    for _, ln in sorted(lines):
        print(ln)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='*')
    ap.add_argument('--published', action='store_true')
    ap.add_argument('--tags', type=int, default=2)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    rows = load()
    if a.report:
        report(rows)
        return
    targets = [(k, '') for k in a.keywords] + (published_targets(a.tags) if a.published else [])
    if not targets:
        ap.print_help()
        return
    today = datetime.date.today().isoformat()
    done = {r['keyword'] for r in rows if r['date'] == today}
    new = []
    for k, expected in targets:
        if k in done:
            continue
        rank, url, total = check(k)
        new.append({'date': today, 'keyword': k, 'rank': rank, 'url': url, 'expected_url': expected, 'total': total})
        done.add(k)
    if new:
        first = not RANK.exists()
        with RANK.open('a', encoding='utf-8-sig' if first else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if first:
                w.writeheader()
            w.writerows(new)
    print(f'[{today}] 새로 확인 {len(new)}개 (오늘 이미 확인한 {len(targets) - len(new)}개 생략)\n')
    report(load())


if __name__ == '__main__':
    main()
