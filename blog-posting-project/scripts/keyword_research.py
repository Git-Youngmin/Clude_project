#!/usr/bin/env python3
"""키워드 종합 분석: 수요·단가(검색광고 API) + 경쟁·내 노출(블로그 검색 API) + 추세(검색어 트렌드 API).
주제 고르기의 기본 도구. 결과는 index/keyword_research.csv에 쌓인다.

사용:
  python scripts/keyword_research.py 키워드1 키워드2 ... [--expand 15] [--ages 40] [--no-trend] [--refresh]
  python scripts/keyword_research.py --from-ranked [--expand 20]    상위노출된 내 키워드의 연관어로 다음 후보 찾기
  - --expand N   : 입력 키워드의 연관 키워드 중 가치지수 상위 N개를 함께 분석(아직 안 쓴 것만)
  - --ages 40    : 검색어 트렌드를 40세 이상 검색자로 한정(30, 50도 가능). 기본은 전체
  - --from-ranked: index/rank_history.csv에서 내 글이 상위 20위 안에 든 키워드를 씨앗으로 쓴다(rank_check.py 먼저)
  - 같은 날 이미 분석한 키워드는 저장된 결과를 다시 쓴다(--refresh로 새로 조회)

지표 (모두 판단 보조용 상대값. 확정 판단은 사람이)
  검색량·입찰가·가치지수 : keyword_volume.py와 같음 (가치지수 = 검색량×모바일 중간 입찰가/100만)
  문서수   : 블로그 검색 결과 총 개수(블로그 검색 API total)
  포화도   : 문서수 ÷ 월 검색량. 낮을수록 검색량 대비 글이 적다
  최근7일  : 최신순 상위 100개 중 최근 7일 안에 쓰인 글 수. 100개가 모두 7일 안이면 100개가 쌓인 일수로
             7일치를 추정(예: 3일에 100개 → 233). 날짜가 일 단위라 대략값
  내순위   : 정확도순 상위 100개 안에서 내 블로그 글의 위치(없으면 -). 실제 검색 화면(스마트블록·AI 브리핑) 순위와
             다를 수 있다(추정). "노출 가능성 확인"용
  추세     : 최근 3개월 평균 ÷ 그 전 3개월 평균 - 1 (검색어 트렌드, 월 단위 13개월)
  성수기   : 최근 13개월 중 검색 비율이 가장 높았던 달
  기회지수 : 가치지수 ÷ √포화도. 단가가 높고 경쟁이 덜한 키워드를 위로 올리는 보조 정렬값
"""
import argparse, csv, datetime, math, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api
import keyword_volume as kv
from common import file_key

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'index' / 'keyword_research.csv'
RANK = ROOT / 'index' / 'rank_history.csv'
BLOG_ID = 'hym980610'
COLS = ['date', 'keyword', 'total', 'bid', 'value', 'docs', 'saturation', 'recent7', 'my_rank', 'my_url',
        'trend_pct', 'peak_month', 'ages', 'opportunity']
AGES = {'30': ['5', '6', '7', '8', '9', '10', '11'], '40': ['7', '8', '9', '10', '11'], '50': ['9', '10', '11']}


def blog_search(q, sort, display=100):
    return naver_api.hub_request('GET', '/search/v1/blog', query={'query': q, 'display': display, 'start': 1,
                                                                   'sort': sort, 'format': 'json'})


def mine(item):
    return BLOG_ID in (item.get('bloggerlink', '') + ' ' + item.get('link', ''))


def competition(q):
    """문서수, 내 순위·주소 (정확도순 1회) + 최근 7일 발행 수 (최신순 1회)."""
    sim = blog_search(q, 'sim')
    rank, url = '-', ''
    for i, it in enumerate(sim.get('items', []), 1):
        if mine(it):
            rank, url = i, it.get('link', '').split('?')[0]
            break
    new = blog_search(q, 'date')
    since = (datetime.date.today() - datetime.timedelta(days=7)).strftime('%Y%m%d')
    items = new.get('items', [])
    recent = sum(1 for it in items if it.get('postdate', '') >= since)
    dates = [it['postdate'] for it in items if len(it.get('postdate', '')) == 8]
    if len(items) >= 100 and recent == len(items) and dates:
        # 100개가 7일 안에 다 차면 100에서 막히므로, 100개가 쌓인 기간(일, 오늘 포함)으로 7일치를 추정
        span = (datetime.date.today() - datetime.datetime.strptime(min(dates), '%Y%m%d').date()).days + 1
        recent = round(len(items) * 7 / max(span, 1))
    return sim.get('total', 0), recent, rank, url


def trends(kws, ages=None):
    """키워드별 (추세 %, 성수기 월). 5개씩 묶어 월 단위 13개월."""
    end = datetime.date.today().replace(day=1) - datetime.timedelta(days=1)          # 지난달 말
    start = (end.replace(day=1) - datetime.timedelta(days=365)).replace(day=1)        # 13개월 전 1일
    out = {}
    for i in range(0, len(kws), 5):
        batch = kws[i:i + 5]
        body = {'startDate': start.isoformat(), 'endDate': end.isoformat(), 'timeUnit': 'month',
                'keywordGroups': [{'groupName': k, 'keywords': [k]} for k in batch]}
        if ages:
            body['ages'] = AGES[ages]
        res = naver_api.hub_request('POST', '/search-trend/v1/search', body=body, n=len(batch))
        for r in res.get('results', []):
            data = [d['ratio'] for d in r.get('data', [])]
            if len(data) < 6:
                out[r['title']] = ('', '')
                continue
            last3, prev3 = sum(data[-3:]) / 3, sum(data[-6:-3]) / 3
            pct = round((last3 / prev3 - 1) * 100) if prev3 else ''
            peak = max(r['data'], key=lambda d: d['ratio'])['period'][5:7].lstrip('0') + '월'
            out[r['title']] = (pct, peak)
    return out


def written_titles():
    names = []
    for path in (ROOT / 'index' / 'articles.csv', ROOT / 'index' / 'published.csv'):
        if path.exists():
            with path.open(encoding='utf-8-sig') as f:
                names += [re.sub(r'\s', '', r.get('title', '')) for r in csv.DictReader(f)]
    return names


def ranked_seeds(limit=20):
    if not RANK.exists():
        sys.exit('index/rank_history.csv가 없습니다. 먼저 python scripts/rank_check.py --published 를 실행하세요.')
    latest = {}
    with RANK.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            latest[r['keyword']] = r
    return [k for k, r in latest.items() if str(r['rank']).isdigit() and int(r['rank']) <= limit]


def load_today():
    if not OUT.exists():
        return {}
    today = datetime.date.today().isoformat()
    with OUT.open(encoding='utf-8-sig') as f:
        return {(r['keyword'], r['ages']): r for r in csv.DictReader(f) if r['date'] == today}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='*')
    ap.add_argument('--expand', type=int, default=0)
    ap.add_argument('--ages', choices=list(AGES))
    ap.add_argument('--no-trend', action='store_true')
    ap.add_argument('--from-ranked', action='store_true')
    ap.add_argument('--refresh', action='store_true')
    a = ap.parse_args()
    seeds = list(a.keywords)
    if a.from_ranked:
        seeds += ranked_seeds()
        a.expand = a.expand or 20
        print(f'씨앗(내 글이 상위 20위 안인 키워드) {len(seeds)}개: {", ".join(seeds[:15])}{" …" if len(seeds) > 15 else ""}')
    if not seeds:
        ap.print_help()
        return

    c = kv.collect(seeds, bid=True, related=max(a.expand * 3, 0), refresh=a.refresh)
    rows = dict(c['rows'])
    kv.save(c['fresh'] + c['top'])
    if a.expand:
        done = written_titles()
        fresh_rel = [r for r in c['top'] if not any(r['keyword'] in t for t in done)]
        for r in sorted(fresh_rel, key=lambda r: -(r['value'] or 0))[:a.expand]:
            rows[r['keyword']] = r
    kws = list(rows)
    ages = a.ages or ''
    cached = {} if a.refresh else load_today()
    todo = [k for k in kws if (k, ages) not in cached]

    comp = {k: competition(k) for k in todo}
    tr = {} if a.no_trend or not todo else trends(todo, a.ages)
    out = []
    for k in kws:
        if (k, ages) in cached:
            out.append(cached[(k, ages)])
            continue
        r = rows[k]
        docs, recent, rank, url = comp[k]
        sat = round(docs / r['total'], 1) if r['total'] else ''
        opp = round(r['value'] / math.sqrt(sat), 1) if r['value'] and sat else 0
        pct, peak = tr.get(k, ('', ''))
        out.append({'date': c['today'], 'keyword': k, 'total': r['total'], 'bid': r['bid'], 'value': r['value'],
                    'docs': docs, 'saturation': sat, 'recent7': recent, 'my_rank': rank, 'my_url': url,
                    'trend_pct': pct, 'peak_month': peak, 'ages': ages, 'opportunity': opp})
    if todo:
        new = not OUT.exists()
        with OUT.open('a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if new:
                w.writeheader()
            w.writerows([r for r in out if r['keyword'] in todo])

    out.sort(key=lambda r: -float(r['opportunity'] or 0))
    print(f"\n[{c['today']}] 키워드 종합 분석 {len(out)}개 (새로 분석 {len(todo)} · 오늘 분석분 재사용 {len(out) - len(todo)})"
          + (f" · 트렌드 연령 {ages}세 이상" if ages else ''))
    print(f"{'키워드':<16}{'검색량':>8}{'입찰가':>8}{'가치':>7}{'문서수':>10}{'포화도':>7}{'최근7일':>7}"
          f"{'내순위':>6}{'추세':>7}{'성수기':>6}{'기회':>7}")
    for r in out:
        pct = f"{int(r['trend_pct']):+d}%" if str(r['trend_pct']).lstrip('-').isdigit() else '-'
        bid = int(r['bid']) if str(r['bid']).isdigit() else 0
        print(f"{r['keyword']:<16}{int(r['total']):>8,}{bid:>8,}{float(r['value'] or 0):>7}{int(r['docs']):>10,}"
              f"{str(r['saturation']):>7}{str(r['recent7']):>7}{str(r['my_rank']):>6}{pct:>7}{r['peak_month'] or '-':>6}"
              f"{float(r['opportunity'] or 0):>7}")
    print('\n해석: 가치↑(단가×수요) · 포화도↓(검색량 대비 글이 적음) · 최근7일↓(새 글 경쟁 약함) · 추세↑ · 내순위 숫자면 이미 노출 중'
          '\n저장: index/keyword_research.csv, 검색량은 index/keyword_volume.csv. 호출 현황: python scripts/naver_api.py --status')


if __name__ == '__main__':
    main()
