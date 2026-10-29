#!/usr/bin/env python3
"""발행 글 누락 확인: 발행한 글이 네이버 블로그 검색에 들어가 있는지(색인 여부) 본다. 결과는 index/index_check.csv에 쌓인다.

사용:
  python scripts/index_check.py                 발행 글 전체(최근 7일 안에 '색인'으로 확인된 글은 건너뜀)
  python scripts/index_check.py --recent 5      최근 발행 5편만 (새 글은 발행 다음 날 확인 권장)
  python scripts/index_check.py --report        최근 결과 요약(API 미발견 글 목록)

방법: 블로그 검색 API에 발행 제목 전체를 넣고, 결과 최대 1,000개 안에서 내 글 번호(log_no)를 찾는다.
- 색인: 찾음. 검색 대상에 들어가 있다는 뜻일 뿐, **결과 안의 위치는 실제 검색 화면 순위와 무관**하다
  (2026-10-04 확인: 실제 2~3위 글이 API에서 955번째). 그래서 위치는 기록만 하고 판단에 쓰지 않는다
- API 미발견: 결과가 1,000개 이하인데 내 글이 없다. **누락이라고 단정하지 않는다**: 2026-10-04 첫 실행에서 블덱스가
  '노출'로 표시한 글(위고비·마운자로)도 API 미발견으로 나왔다. 공식 API의 검색 대상이 실제 검색과 다르다. 네이버 검색에서
  제목으로 직접 확인하고, 그래도 안 보이면 누락으로 본다. 전체 70편 중 색인 46 · 미발견 4 · 판단 불가 20(첫 실행)
- 판단 불가: 결과가 1,000개를 넘고 못 찾음(API가 1,000개까지만 준다). 참고: 발행 제목 전체를 그대로 넣으면 결과가 5만 개여도 내 글이 1번째로 오는 경우가 많다(2026-10-29, find_published.py)
- 실제 순위는 이 도구로 알 수 없다. 블덱스 화면이나 직접 검색으로 보고 index/serp_observations.csv에 기록한다
- 호출: 글 1편에 최대 10회(100개씩). 하루 한도 25,000회
"""
import argparse, csv, datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / 'index' / 'published.csv'
OUT = ROOT / 'index' / 'index_check.csv'
COLS = ['date', 'log_no', 'title', 'status', 'position', 'total']
LABEL = {'Y': '색인', 'N': 'API 미발견', '?': '판단 불가'}


def check(log_no, title):
    total, start = 0, 1
    while start <= 1000:
        res = naver_api.hub_request('GET', '/search/v1/blog', query={'query': title, 'display': 100, 'start': start,
                                                                       'sort': 'sim'})
        total = res.get('total', 0)
        items = res.get('items', [])
        for i, it in enumerate(items, start):
            if log_no in it.get('link', ''):
                return 'Y', i, total
        if not items or start + 100 > min(total, 1000):
            break
        start += 100
    return ('?' if total > 1000 else 'N'), '', total


def load():
    if not OUT.exists():
        return []
    with OUT.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def report(rows):
    latest = {}
    for r in rows:
        latest[r['log_no']] = r
    c = {k: [r for r in latest.values() if r['status'] == k] for k in LABEL}
    print(f"발행 글 {len(latest)}편 · 색인 {len(c['Y'])} · 누락 의심 {len(c['N'])} · 판단 불가 {len(c['?'])} (최근 확인 기준)")
    for k in ('N', '?'):
        for r in c[k]:
            print(f"  {LABEL[k]} | {r['date']} | {r['title'][:40]} (결과 {r['total']}개)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--recent', type=int, default=0)
    ap.add_argument('--report', action='store_true')
    a = ap.parse_args()
    rows = load()
    if a.report:
        report(rows)
        return
    with PUB.open(encoding='utf-8-sig') as f:
        pubs = [r for r in csv.DictReader(f) if r.get('log_no') and r.get('title')]
    pubs.sort(key=lambda r: r['log_no'], reverse=True)          # log_no가 클수록 최근 글
    if a.recent:
        pubs = pubs[:a.recent]
    week = (datetime.date.today() - datetime.timedelta(days=7)).isoformat()
    ok = {r['log_no'] for r in rows if r['status'] == 'Y' and r['date'] >= week}
    today = datetime.date.today().isoformat()
    new = []
    for r in pubs:
        if r['log_no'] in ok:
            continue
        status, pos, total = check(r['log_no'], r['title'])
        new.append({'date': today, 'log_no': r['log_no'], 'title': r['title'], 'status': status,
                    'position': pos, 'total': total})
    if new:
        first = not OUT.exists()
        with OUT.open('a', encoding='utf-8-sig' if first else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if first:
                w.writeheader()
            w.writerows(new)
    print(f'[{today}] 새로 확인 {len(new)}편 (최근 7일 안에 색인 확인된 {len(pubs) - len(new)}편 생략)\n')
    report(load())


if __name__ == '__main__':
    main()
