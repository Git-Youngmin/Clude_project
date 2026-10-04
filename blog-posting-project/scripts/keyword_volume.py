#!/usr/bin/env python3
"""네이버 검색광고 API로 키워드의 월간 검색량과 광고 입찰가(단가 지표)를 조회한다. (표준 라이브러리만 사용)

사용:
  python scripts/keyword_volume.py 키워드1 키워드2 ... [--bid] [--related 20] [--save] [--refresh]
  - 키워드는 몇 개든 된다. 키워드 도구 제한(한 번에 5개) 때문에 5개씩 나눠 호출한다
  - --bid       : 모바일 중간 입찰가(최근 28일, 원)와 가치지수를 함께 출력. 고단가 판단용
  - --related N : 함께 나온 연관 키워드를 검색량 순으로 N개까지 출력(기본 0). 연관은 캐시하지 않아 호출이 생긴다
  - --save      : 새로 조회한 결과를 index/keyword_volume.csv에 조회일과 함께 추가
  - 캐시: keyword_volume.csv에 최근 --max-age일(기본 7일) 안의 기록이 있으면 API를 부르지 않고 그 값을 쓴다.
    검색량은 30일 합계라 며칠 사이에는 거의 변하지 않는다. 새로 받으려면 --refresh
  - 호출 간격·횟수 제한, 429 대기, 호출 로그는 scripts/naver_api.py가 맡는다 (상태: python scripts/naver_api.py --status)

공식 규칙(naver.github.io/searchad-apidoc, 2026-10-04 확인):
  - 검색량(GET /keywordstool)은 최근 30일 PC·모바일 합계, 10 미만은 "<10"
  - 입찰가(POST /estimate/median-bid/keyword)는 광고주가 내는 클릭당 입찰가의 중간값. 허용 범위 70~100,000
    (네이버 최소 입찰가 70원과 일치해 원 단위로 해석). 한 번에 최대 200개

광고클릭(clicks): 최근 30일 광고 1개당 평균 월 클릭 수(PC+모바일, keywordstool의 monthlyAve*ClkCnt).
  광고를 실제로 누르는 검색자가 있는지 보는 보조값. 높으면 광고주가 돈을 쓰는 상업성 키워드(추정)
해석 주의: 입찰가는 광고주 단가이지 애드포스트 수익이 아니다. 주제 간 "상대적인 광고 가치" 비교에만 쓴다.
가치지수 = 월 검색량 × 모바일 중간 입찰가 / 1,000,000 (상대값, 단위 없음)
"""
import argparse, csv, datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'index' / 'keyword_volume.csv'
COLS = ['date', 'keyword', 'pc', 'mobile', 'total', 'comp', 'bid', 'value', 'hint', 'clicks']


def volumes(hints):
    q = {'hintKeywords': ','.join(hints), 'showDetail': 1}
    return naver_api.request('GET', '/keywordstool', query=q, n=len(hints)).get('keywordList', [])


def median_bids(keywords):
    out = {}
    for i in range(0, len(keywords), 200):
        chunk = keywords[i:i + 200]
        body = {'device': 'MOBILE', 'period': 'MONTH', 'items': chunk}
        for it in naver_api.request('POST', '/estimate/median-bid/keyword', body=body, n=len(chunk)).get('estimate', []):
            out[it.get('keyword', '')] = it.get('bid', 0)
    return out


def num(v):
    """'<10'은 0으로 합산하되 표시는 원문 유지."""
    return int(v) if str(v).isdigit() else 0


def load_cache(max_age, need_bid):
    if not OUT.exists():
        return {}
    cutoff = (datetime.date.today() - datetime.timedelta(days=max_age)).isoformat()
    cache = {}
    with OUT.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if r['date'] < cutoff or (need_bid and r.get('bid', '') == ''):
                continue
            if r['keyword'] not in cache or r['date'] >= cache[r['keyword']]['date']:
                r['total'] = int(r['total'] or 0)
                r['bid'] = int(r['bid']) if str(r.get('bid', '')).isdigit() else r.get('bid', '')
                r['value'] = float(r['value']) if r.get('value') not in (None, '') else ''
                cache[r['keyword']] = r
    return cache


def collect(keywords, bid=False, related=0, refresh=False, max_age=7):
    """검색량(+입찰가)을 캐시 우선으로 모은다. 다른 스크립트(keyword_research.py)도 이 함수를 쓴다."""
    # API는 키워드 안의 공백을 받지 않으므로 붙여서 조회한다(네이버 검색량도 띄어쓰기 무시 기준)
    kws = list(dict.fromkeys(k.replace(' ', '') for k in keywords if k.strip()))
    today = datetime.date.today().isoformat()
    cache = {} if refresh else load_cache(max_age, bid)
    rows = {k: dict(cache[k], hint='Y') for k in kws if k in cache}
    from_cache = set(rows)
    todo = [k for k in kws if k not in rows]
    if related and not todo and kws:
        todo = kws[:5]          # 연관 키워드가 필요하면 최소 한 묶음은 호출한다
    fresh, rel, calls = [], {}, 0
    for i in range(0, len(todo), 5):
        batch = todo[i:i + 5]
        calls += 1
        for it in volumes(batch):
            k = it.get('relKeyword', '')
            pc, mo = it.get('monthlyPcQcCnt', ''), it.get('monthlyMobileQcCnt', '')
            clk = sum(float(it.get(f) or 0) for f in ('monthlyAvePcClkCnt', 'monthlyAveMobileClkCnt')
                      if str(it.get(f, '')).replace('.', '', 1).isdigit())
            row = {'date': today, 'keyword': k, 'pc': pc, 'mobile': mo, 'total': num(pc) + num(mo),
                   'comp': it.get('compIdx', ''), 'bid': '', 'value': '', 'hint': 'Y' if k in kws else 'N',
                   'clicks': round(clk, 1)}
            if k in kws:
                if k not in rows or rows[k]['date'] != today:
                    rows[k] = row
                    fresh.append(row)
                    from_cache.discard(k)
            else:
                rel.setdefault(k, row)
    top = sorted(rel.values(), key=lambda r: -r['total'])[:related]
    if bid:
        need = [r for r in list(rows.values()) + top if r.get('bid', '') == '']
        if need:
            calls += 1
            bids = median_bids([r['keyword'] for r in need])
            for r in need:
                b = bids.get(r['keyword'], 0)
                r['bid'], r['value'] = b, round(r['total'] * b / 1_000_000, 1)
    return {'kws': kws, 'rows': rows, 'top': top, 'fresh': fresh, 'calls': calls, 'cached': len(from_cache),
            'today': today}


def migrate():
    """CSV 머리글이 COLS와 다르면(칸 추가 전 파일) 새 머리글로 다시 쓴다. 예전 행의 새 칸은 비운다."""
    if not OUT.exists():
        return
    with OUT.open(encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames == COLS:
            return
        old = list(rd)
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction='ignore')
        w.writeheader()
        w.writerows(old)


def save(rows):
    rows = [r for r in rows if r['date'] == datetime.date.today().isoformat()]
    if not rows:
        return 0
    migrate()
    new = not OUT.exists()
    with OUT.open('a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction='ignore')
        if new:
            w.writeheader()
        w.writerows(rows)
    return len(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='+')
    ap.add_argument('--bid', action='store_true')
    ap.add_argument('--related', type=int, default=0)
    ap.add_argument('--save', action='store_true')
    ap.add_argument('--refresh', action='store_true', help='캐시를 무시하고 새로 조회')
    ap.add_argument('--max-age', type=int, default=7, help='캐시 유효 일수(기본 7)')
    a = ap.parse_args()
    c = collect(a.keywords, a.bid, a.related, a.refresh, a.max_age)
    kws, rows, top = c['kws'], c['rows'], c['top']

    order = sorted(rows.values(), key=lambda r: -(r['value'] or 0) if a.bid else -r['total'])
    head = f"{'키워드':<18}{'PC':>8}{'모바일':>9}{'합계':>9}  {'경쟁':<3}"
    head += f"{'입찰가(원)':>10}{'가치지수':>9}" if a.bid else ''
    line = lambda r: (f"{r['keyword']:<18}{r['pc']:>8}{r['mobile']:>9}{r['total']:>9}  {r['comp']:<3}"
                      + (f"{r['bid']:>10,}{r['value']:>9}" if a.bid else ''))
    print(f'[조회일 {c["today"]}] 검색량은 최근 30일, 입찰가는 모바일 중간값(최근 28일). "<10"은 합계에서 0 처리')
    print(f'API 호출 {c["calls"]}회 · 캐시 사용 {c["cached"]}개(최근 {a.max_age}일 기록, 날짜는 csv 참고)\n')
    print(head)
    for r in order:
        print(line(r))
    for k in kws:
        if k not in rows:
            print(f'{k:<18}  (결과 없음: 검색량이 매우 적거나 API가 인식하지 못한 키워드)')
    if top:
        print(f'\n연관 키워드 상위 {len(top)}개')
        for r in top:
            print(line(r))
    if a.save:
        n = save(c['fresh'] + top)
        if n:
            print(f'\n저장: {OUT.relative_to(ROOT)} (+{n}행)')


if __name__ == '__main__':
    main()
