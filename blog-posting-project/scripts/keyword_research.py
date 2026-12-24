#!/usr/bin/env python3
"""키워드 종합 분석: 수요·단가(검색광고 API) + 경쟁·내 노출(블로그 검색 API) + 추세(검색어 트렌드 API).
주제 고르기의 기본 도구. 결과는 index/keyword_research.csv에 쌓인다.

사용:
  python scripts/keyword_research.py 키워드1 키워드2 ... [--expand 15] [--ages 40] [--no-trend] [--refresh]
  python scripts/keyword_research.py --from-ranked [--expand 20]    상위노출된 내 키워드의 연관어로 다음 후보 찾기
  - --expand N   : 입력 키워드의 연관 키워드 중 가치지수 상위 N개를 함께 분석(아직 안 쓴 것만)
  - --ages 40    : 검색어 트렌드를 40세 이상 검색자로 한정(30, 50도 가능). 기본은 전체
  - --from-ranked: index/serp_observations.csv(블덱스·직접 확인한 실제 순위)에서 내 글이 20위 안에 든 키워드를 씨앗으로 쓴다
  - --level 저|중|고: 내 블로그 수준(기본 MY_LEVEL). 이 수준으로 공략하기 어려운 키워드에 표시(✕)
  - 같은 날 이미 분석한 키워드는 저장된 결과를 다시 쓴다(--refresh로 새로 조회)

지표 (모두 판단 보조용 상대값. 확정 판단은 사람이)
  검색량·입찰가·가치지수 : keyword_volume.py와 같음 (가치지수 = 검색량×모바일 중간 입찰가/100만)
  문서수   : 블로그 검색 결과 총 개수(블로그 검색 API total)
  ※ 2027-01-25 16:00(KST)부터 검색 API가 총 개수를 200에서 자르고 최신순을 없앤다(naver_api.py 설명).
    그때부터 문서수는 200 미만일 때만 남고(포화도·등급도 같음), 월발행·황금점수·최근7일·뉴스7일은 빈 칸('-')이 된다.
    점수(score_v2.py)는 마지막 측정값을 이어 쓴다. 아래 설명의 100개·최신순은 적용 전 기준이다
  포화도   : 문서수 ÷ 월 검색량. 낮을수록 검색량 대비 글이 적다. 문서수에 tistory 등 외부 블로그가 섞여 있다
  등급     : 포화도 기준 S(<0.5) A(0.5~1) B(1~3) C(3 이상). 마피아넷 황금키워드 가이드의 구간을 빌림(2026-10-04 사용자 제공 PDF).
             단일어 키워드끼리 비교할 때만 의미가 있다(여러 단어 키워드는 문서수가 부풀어 C로 쏠림). 참고용
  월발행   : 네이버 블로그(blog.naver.com) 글만 센 최근 30일 새 글 수 추정. 최신순 100개가 30일 안에 다 차면
             100개가 쌓인 일수로 환산(일 단위 날짜라 대략값). 외부 블로그는 세지 않는다(사용자는 네이버 블로그만 운영)
  황금점수 : 월 검색량 ÷ (월발행+1). 높을수록 수요 대비 새 글 공급이 적다
  공략     : 이 키워드를 노리려면 필요한 블로그 수준. 검색량 구간으로만 정한다: 저(100~1,000) 중(~5,000) 고(그 이상).
             검색량 100 미만은 '수요↓'. 구간은 마피아넷 가이드에서 빌렸고, 포화도 조건은 뺐다(band() 설명). 경험칙
  의도     : 키워드 끝말로 나눈 검색 의도(비용/비교/방법/증상/정보). 제목·구조를 정할 때 쓴다
  시즌     : 13개월 중 최고 달 ÷ 월평균. 2 이상이면 특정 시기에 몰리는 키워드(성수기 1~2개월 전에 쓴다)
  성수기량 : 성수기 달의 예상 월 검색량 = 현재 검색량 × (최고 달 비율 ÷ 지난달 비율). 데이터랩 비율을 검색광고 30일
             검색량에 맞춰 환산한 대략값(마피아넷의 월별 검색량 표와 같은 방식으로 추정)
  광고클릭 : 광고 1개당 월 평균 클릭 수(keyword_volume.py 설명). 높으면 상업성이 강한 키워드
  뉴스7일  : 최근 7일 뉴스 기사 수(뉴스 검색 API 최신순 100개 기준, 다 차면 일수로 환산). 높으면 지금 이슈가 있는 주제.
             소재·날짜 훅 찾기용. 기사 내용은 원문을 열어 확인한다
  최근7일  : 최신순 상위 100개 중 최근 7일 안에 쓰인 글 수. 100개가 모두 7일 안이면 100개가 쌓인 일수로
             7일치를 추정(예: 3일에 100개 → 233). 날짜가 일 단위라 대략값
  내순위   : 정확도순 상위 100개 안에서 내 블로그 글의 위치. **실제 검색 화면 순위와 다르다(2026-10-04 확인:
             발행 글 제목 그대로 검색해도 대부분 안 나옴).** CSV에만 남기고 화면에는 출력하지 않는다
  추세     : 최근 3개월 평균 ÷ 그 전 3개월 평균 - 1 (검색어 트렌드, 월 단위 13개월)
  성수기   : 최근 13개월 중 검색 비율이 가장 높았던 달
  정렬     : 내 수준으로 공략 가능한 것 먼저, 그 안에서 가치지수 순
"""
import argparse, csv, datetime, pathlib, re, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api
import keyword_volume as kv

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'index' / 'keyword_research.csv'
RANK = ROOT / 'index' / 'serp_observations.csv'
BLOG_ID = 'hym980610'
# 내 블로그 수준(저·중·고) 추정. 근거는 docs/TOPIC_SCORING.md §1-1 '내 블로그 수준'. 성과가 쌓이면 갱신한다
MY_LEVEL = '중'
LEVELS = ['저', '중', '고']
COLS = ['date', 'keyword', 'total', 'bid', 'value', 'docs', 'saturation', 'recent7', 'my_rank', 'my_url',
        'trend_pct', 'peak_month', 'ages',
        'grade', 'naver_month', 'golden', 'band', 'intent', 'season', 'news7', 'peak_vol', 'clicks']
INTENTS = [('비용', ('비용', '가격', '금액', '수술비', '보험', '실비', '실손', '급여', '본인부담')),
           ('비교', ('추천', '비교', '차이', '순위', '종류', 'vs')),
           ('방법', ('방법', '하는법', '검사', '치료', '관리', '운동', '청구', '신청', '먹는법')),
           ('증상', ('증상', '원인', '통증', '이유', '초기', '저림', '붓기'))]
AGES = {'30': ['5', '6', '7', '8', '9', '10', '11'], '40': ['7', '8', '9', '10', '11'], '50': ['9', '10', '11']}


def blog_search(q, sort, want=100):
    return naver_api.hub_search('/search/v1/blog', q, sort, want)


def mine(item):
    return BLOG_ID in (item.get('bloggerlink', '') + ' ' + item.get('link', ''))


def competition(q):
    """(문서수, 최근 7일 발행 수, 내 순위, 주소, 월발행). 잴 수 없는 값은 ''.
    정확도순 상위 100개(새 기준은 20개씩 5회) + 최신순 100개(새 기준에는 없음)."""
    sim = blog_search(q, 'sim')
    rank, url = '-', ''
    for i, it in enumerate(sim.get('items', []), 1):
        if mine(it):
            rank, url = i, it.get('link', '').split('?')[0]
            break
    spec = naver_api.hub_spec()
    total = sim.get('total', 0)
    docs = '' if spec['total_cap'] and total >= spec['total_cap'] else total   # 잘린 값은 문서수가 아니다
    if not spec['date_sort']:
        return docs, '', rank, url, ''
    items = blog_search(q, 'date').get('items', [])
    return docs, new_posts(items, 7), rank, url, new_posts(items, 30, naver_only=True)


def new_posts(items, days, naver_only=False):
    """최신순 items에서 최근 days일 안의 글 수. 100개가 그 기간 안에 다 차면 쌓인 일수(오늘 포함)로 환산."""
    # postdate는 한국 날짜라 서버(UTC) 날짜로 계산하면 자정 직후 글이 '내일'로 잡혀 0으로 나누게 된다
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date()
    dated = [(datetime.datetime.strptime(it['postdate'], '%Y%m%d').date(), it) for it in items
             if len(it.get('postdate', '')) == 8]
    if not dated:
        return 0
    pick = lambda xs: [d for d, it in xs if not naver_only or 'blog.naver.com' in it.get('link', '')]
    oldest = min(d for d, _ in dated)
    if len(items) >= 100 and (today - oldest).days < days:
        return round(len(pick(dated)) * days / max(1, (today - oldest).days + 1))
    return len(pick([(d, it) for d, it in dated if (today - d).days < days]))


def news7(q):
    """최근 7일 뉴스 기사 수(최신순 100개 기준). 100개가 7일 안에 다 차면 일수로 환산. 최신순이 없으면 ''."""
    if not naver_api.hub_spec()['date_sort']:
        return ''
    res = naver_api.hub_request('GET', '/search/v1/news', query={'query': q, 'display': 100, 'start': 1, 'sort': 'date'})
    today = datetime.datetime.now(datetime.timezone.utc).date()
    dates = []
    for it in res.get('items', []):
        try:
            dates.append(datetime.datetime.strptime(it['pubDate'][:16], '%a, %d %b %Y').date())
        except (KeyError, ValueError):
            pass
    if not dates:
        return 0
    if len(dates) >= 100 and (today - min(dates)).days < 7:
        return round(len(dates) * 7 / ((today - min(dates)).days + 1))
    return sum(1 for d in dates if (today - d).days < 7)


def grade(sat):
    return '' if sat == '' else 'S' if sat < 0.5 else 'A' if sat < 1 else 'B' if sat < 3 else 'C'


def band(total, sat=None):
    """필요한 블로그 수준을 검색량 구간으로 정한다(마피아넷 가이드의 구간: 저 ~1,000 · 중 ~5,000 · 고 그 이상).
    포화도는 쓰지 않는다: API 문서수가 부분 일치 글까지 세서 여러 단어 키워드에서 크게 부풀고,
    실제로 포화도 150인 키워드에서 2위를 했다(2026-10-04 보정, docs/TOPIC_SCORING.md §1-1)."""
    if total < 100:
        return '수요↓'
    return '저' if total <= 1000 else '중' if total <= 5000 else '고'


def intent(k):
    for name, words in INTENTS:
        if any(w in k for w in words):
            return name
    return '정보'


TREND_ERROR = '검색 트렌드 API 호출 오류'   # 가끔 400으로 오는 일시 오류(2026-12-24, 같은 요청이 다시 하면 성공)
TREND_WAITS = (3, 10)


def trend_request(body, n):
    """일시 오류는 다시 시도하고, 계속 실패하면 None(그 묶음의 추세는 빈 칸). 다른 오류(인증·429)는 그대로 멈춘다."""
    for wait in (0,) + TREND_WAITS:
        if wait:
            time.sleep(wait)
        try:
            return naver_api.hub_request('POST', '/search-trend/v1/search', body=body, n=n)
        except SystemExit as e:
            if TREND_ERROR not in str(e):
                raise
    names = ', '.join(g['groupName'] for g in body['keywordGroups'])
    print(f'  추세 조회 실패(빈 칸으로 저장, --refresh로 다시): {names}')
    return None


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
        res = trend_request(body, len(batch))
        for r in (res or {}).get('results', []):
            data = [d['ratio'] for d in r.get('data', [])]
            if len(data) < 6:
                out[r['title']] = ('', '', '', '')
                continue
            last3, prev3 = sum(data[-3:]) / 3, sum(data[-6:-3]) / 3
            pct = round((last3 / prev3 - 1) * 100) if prev3 else ''
            peak = max(r['data'], key=lambda d: d['ratio'])['period'][5:7].lstrip('0') + '월'
            season = round(max(data) / (sum(data) / len(data)), 1) if sum(data) else ''
            ratio = round(max(data) / data[-1], 2) if data[-1] else ''
            out[r['title']] = (pct, peak, season, ratio)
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
        sys.exit('index/serp_observations.csv가 없습니다. 블덱스나 직접 검색으로 확인한 내 글 순위를 먼저 기록하세요.')
    latest = {}
    with RANK.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            latest[r['keyword']] = r
    return [k for k, r in latest.items() if str(r.get('my_rank', '')).isdigit() and int(r['my_rank']) <= limit]


def load_today():
    if not OUT.exists():
        return {}
    today = datetime.date.today().isoformat()
    need_news = naver_api.hub_spec()['date_sort']   # 최신순이 없으면 뉴스7일은 늘 빈 칸
    with OUT.open(encoding='utf-8-sig') as f:
        # 새 지표(grade 등)가 없는 예전 행은 다시 분석한다
        return {(r['keyword'], r['ages']): r for r in csv.DictReader(f) if r['date'] == today and r.get('band') and (not need_news or r.get('news7') not in (None, '')) and r.get('peak_vol') is not None}


def migrate():
    """CSV 머리글이 COLS와 다르면(지표 추가 전 파일) 새 머리글로 다시 쓴다. 예전 행의 새 칸은 비운다."""
    if not OUT.exists():
        return
    with OUT.open(encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        if rd.fieldnames == COLS:
            return
        rows = list(rd)
    with OUT.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='*')
    ap.add_argument('--expand', type=int, default=0)
    ap.add_argument('--ages', choices=list(AGES))
    ap.add_argument('--no-trend', action='store_true')
    ap.add_argument('--from-ranked', action='store_true')
    ap.add_argument('--refresh', action='store_true')
    ap.add_argument('--level', choices=LEVELS, default=MY_LEVEL)
    a = ap.parse_args()
    migrate()
    seeds = list(a.keywords)
    if a.from_ranked:
        seeds += ranked_seeds()
        a.expand = a.expand or 20
        print(f'씨앗(실제 순위 기록에서 내 글이 20위 안인 키워드) {len(seeds)}개: {", ".join(seeds[:15])}{" …" if len(seeds) > 15 else ""}')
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
    news = {k: news7(k) for k in todo}
    tr = {} if a.no_trend or not todo else trends(todo, a.ages)
    out = []
    for k in kws:
        if (k, ages) in cached:
            out.append({**cached[(k, ages)], 'band': band(int(cached[(k, ages)]['total']))})
            continue
        r = rows[k]
        docs, recent, rank, url, month = comp[k]
        sat = round(docs / r['total'], 2) if r['total'] and docs != '' else ''
        pct, peak, season, ratio = tr.get(k, ('', '', '', ''))
        out.append({'date': c['today'], 'keyword': k, 'total': r['total'], 'bid': r['bid'], 'value': r['value'],
                    'docs': docs, 'saturation': sat, 'recent7': recent, 'my_rank': rank, 'my_url': url,
                    'trend_pct': pct, 'peak_month': peak, 'ages': ages,
                    'grade': grade(sat), 'naver_month': month, 'golden': round(r['total'] / (month + 1), 1) if month != '' else '',
                    'band': band(r['total'], sat), 'intent': intent(k), 'season': season,
                    'news7': news[k], 'peak_vol': round(r['total'] * ratio) if ratio else '',
                    'clicks': r.get('clicks', '')})
    if todo:
        new = not OUT.exists()
        with OUT.open('a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if new:
                w.writeheader()
            w.writerows([r for r in out if r['keyword'] in todo])

    reach = LEVELS.index(a.level)
    ok = lambda r: r['band'] in LEVELS and LEVELS.index(r['band']) <= reach
    out.sort(key=lambda r: (not ok(r), -float(r['value'] or 0)))
    print(f"\n[{c['today']}] 키워드 종합 분석 {len(out)}개 (새로 분석 {len(todo)} · 오늘 분석분 재사용 {len(out) - len(todo)})"
          + (f" · 트렌드 연령 {ages}세 이상" if ages else ''))
    print(f"내 수준: {a.level} (✕ = 이 수준으로는 어려움, 추정 기준)")
    print(f"{'':2}{'키워드':<14}{'검색량':>8}{'입찰가':>8}{'가치':>7}{'포화도':>7}{'등급':>3}{'월발행':>7}{'황금':>7}"
          f"{'공략':>4}{'의도':>4}{'추세':>6}{'성수기':>5}{'시즌':>5}{'성수기량':>7}{'광고클릭':>6}{'뉴스7일':>6}")
    shown = lambda v: '-' if v in (None, '') else str(v)   # 잴 수 없었던 값은 0이 아니라 '-'
    for r in out:
        pct = f"{int(r['trend_pct']):+d}%" if str(r['trend_pct']).lstrip('-').isdigit() else '-'
        bid = int(r['bid']) if str(r['bid']).isdigit() else 0
        print(f"{'' if ok(r) else '✕':2}{r['keyword']:<14}{int(r['total']):>8,}{bid:>8,}{float(r['value'] or 0):>7}"
              f"{shown(r['saturation']):>7}{shown(r['grade']):>3}{shown(r['naver_month']):>7}{shown(r['golden']):>7}"
              f"{r['band']:>4}{r['intent']:>4}{pct:>6}{r['peak_month'] or '-':>5}{str(r['season'] or '-'):>5}"
              f"{str(r.get('peak_vol') or '-'):>8}{str(r.get('clicks') if r.get('clicks') not in (None, '') else '-'):>7}"
              f"{shown(r.get('news7')):>6}")
    print('\n해석: 등급 S·A와 황금점수↑ = 수요 대비 글이 적음 · 공략 = 필요한 블로그 수준 · 시즌 2 이상 = 시기 집중'
          ' · 성수기량 = 성수기 예상 월 검색량 · 광고클릭↑ = 상업성 · 뉴스7일↑ = 지금 이슈'
          '\n저장: index/keyword_research.csv, 검색량은 index/keyword_volume.csv. 호출 현황: python scripts/naver_api.py --status')


if __name__ == '__main__':
    main()
