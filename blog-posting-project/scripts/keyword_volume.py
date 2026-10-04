#!/usr/bin/env python3
"""네이버 검색광고 API로 키워드의 월간 검색량과 광고 입찰가(단가 지표)를 조회한다. (표준 라이브러리만 사용)

사용:
  python scripts/keyword_volume.py 키워드1 키워드2 ... [--bid] [--related 20] [--save]
  - 키워드는 몇 개든 된다. 키워드 도구 제한(한 번에 5개) 때문에 5개씩 나눠 간격을 두고 호출한다
  - --bid       : 모바일 중간 입찰가(최근 28일, 원)와 가치지수를 함께 출력. 고단가 판단용
  - --related N : 함께 나온 연관 키워드를 검색량 순으로 N개까지 출력(기본 0)
  - --save      : 결과를 index/keyword_volume.csv에 조회일과 함께 추가

필요한 환경변수(클라우드 환경 설정에 등록, 저장소에 넣지 않는다):
  NAVER_AD_API_KEY(액세스라이선스) NAVER_AD_SECRET_KEY(비밀키) NAVER_AD_CUSTOMER_ID(고객 ID)

공식 규칙(naver.github.io/searchad-apidoc, 2026-10-04 확인):
  - 도메인 api.searchad.naver.com, 헤더 X-Timestamp/X-API-KEY/X-Customer/X-Signature
  - 서명 = base64(HMAC-SHA256(비밀키, "{timestamp}.{METHOD}.{uri}"))
  - 검색량(GET /keywordstool)은 최근 30일 PC·모바일 합계, 10 미만은 "<10"
  - 입찰가(POST /estimate/median-bid/keyword)는 광고주가 내는 클릭당 입찰가의 중간값. 허용 범위 70~100,000
    (네이버 최소 입찰가 70원과 일치해 원 단위로 해석). 한 번에 최대 200개
  - 키워드 도구는 다른 기능보다 호출 속도 제한이 1/5~1/6 수준. 429가 오면 오래 쉬고,
    짧은 시간에 429가 계속 나면 최소 5분 이상 모든 호출을 멈춘다 (2020-12-18 공지)

해석 주의: 입찰가는 광고주 단가이지 애드포스트 수익이 아니다. 주제 간 "상대적인 광고 가치" 비교에만 쓴다.
가치지수 = 월 검색량 × 모바일 중간 입찰가 / 1,000,000 (상대값, 단위 없음)
"""
import argparse, base64, csv, datetime, hashlib, hmac, json, os, pathlib, sys, time
import urllib.error, urllib.parse, urllib.request

BASE = 'https://api.searchad.naver.com'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'index' / 'keyword_volume.csv'
COLS = ['date', 'keyword', 'pc', 'mobile', 'total', 'comp', 'bid', 'value', 'hint']
GAP = 2.0          # 5개 묶음 사이 간격(초)
BACKOFF = 60       # 429 첫 대기(초). 공식 가이드: 다른 기능보다 5~6배 길게


def env(name):
    v = os.environ.get(name, '').strip()
    if not v:
        sys.exit(f'환경변수 {name} 가 없습니다. 클라우드 환경 설정에 등록한 뒤 새 세션에서 실행하세요.')
    return v


def headers(method, uri, key, secret, customer):
    ts = str(round(time.time() * 1000))
    sig = base64.b64encode(hmac.new(secret.encode(), f'{ts}.{method}.{uri}'.encode(), hashlib.sha256).digest()).decode()
    return {'X-Timestamp': ts, 'X-API-KEY': key, 'X-Customer': customer, 'X-Signature': sig,
            'Content-Type': 'application/json; charset=UTF-8'}


def request(method, uri, cred, query=None, body=None):
    url = BASE + uri + ('?' + urllib.parse.urlencode(query) if query else '')
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(3):
        req = urllib.request.Request(url, data=data, method=method, headers=headers(method, uri, *cred))
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            # 오류 응답에 API 키가 그대로 들어오므로 출력 전에 가린다
            text = e.read().decode(errors='replace')[:300]
            for secret in cred:
                text = text.replace(secret, '***')
            if e.code == 429 and attempt < 2:
                wait = BACKOFF * (attempt + 1)
                print(f'  429(호출 과다): {wait}초 대기 후 재시도', file=sys.stderr)
                time.sleep(wait)
                continue
            if e.code == 429:
                sys.exit('429가 반복됩니다. 공식 가이드대로 최소 5분 이상 모든 호출을 멈추고 나중에 다시 하세요.')
            if e.code in (401, 403):
                sys.exit(f'인증 실패({e.code}): 키·비밀키·고객 ID를 확인하세요. '
                         f'비밀키가 바뀐 경우 광고주센터에서 재확인·재발급(2026-07-02 공지). 응답: {text}')
            sys.exit(f'API 오류 {e.code} ({uri}): {text}')
    return {}


def volumes(hints, cred):
    q = {'hintKeywords': ','.join(hints), 'showDetail': 1}
    return request('GET', '/keywordstool', cred, query=q).get('keywordList', [])


def median_bids(keywords, cred):
    out = {}
    for i in range(0, len(keywords), 200):
        body = {'device': 'MOBILE', 'period': 'MONTH', 'items': keywords[i:i + 200]}
        for it in request('POST', '/estimate/median-bid/keyword', cred, body=body).get('estimate', []):
            out[it.get('keyword', '')] = it.get('bid', 0)
    return out


def num(v):
    """'<10'은 0으로 합산하되 표시는 원문 유지."""
    return int(v) if str(v).isdigit() else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='+')
    ap.add_argument('--bid', action='store_true')
    ap.add_argument('--related', type=int, default=0)
    ap.add_argument('--save', action='store_true')
    a = ap.parse_args()
    cred = (env('NAVER_AD_API_KEY'), env('NAVER_AD_SECRET_KEY'), env('NAVER_AD_CUSTOMER_ID'))

    # API는 키워드 안의 공백을 받지 않으므로 붙여서 조회한다(네이버 검색량도 띄어쓰기 무시 기준)
    kws = list(dict.fromkeys(k.replace(' ', '') for k in a.keywords if k.strip()))
    today = datetime.date.today().isoformat()
    rows, related = {}, {}
    for i in range(0, len(kws), 5):
        batch = kws[i:i + 5]
        if i:
            time.sleep(GAP)
        for it in volumes(batch, cred):
            k = it.get('relKeyword', '')
            pc, mo = it.get('monthlyPcQcCnt', ''), it.get('monthlyMobileQcCnt', '')
            row = {'date': today, 'keyword': k, 'pc': pc, 'mobile': mo, 'total': num(pc) + num(mo),
                   'comp': it.get('compIdx', ''), 'bid': '', 'value': '', 'hint': 'Y' if k in kws else 'N'}
            if k in kws:
                rows[k] = row
            else:
                related.setdefault(k, row)
    top = sorted(related.values(), key=lambda r: -r['total'])[:a.related]

    if a.bid:
        bids = median_bids([r['keyword'] for r in list(rows.values()) + top], cred)
        for r in list(rows.values()) + top:
            b = bids.get(r['keyword'], 0)
            r['bid'], r['value'] = b, round(r['total'] * b / 1_000_000, 1)

    order = sorted(rows.values(), key=lambda r: -(r['value'] or 0) if a.bid else -r['total'])
    head = f"{'키워드':<18}{'PC':>8}{'모바일':>9}{'합계':>9}  {'경쟁':<3}"
    head += f"{'입찰가(원)':>10}{'가치지수':>9}" if a.bid else ''
    line = lambda r: (f"{r['keyword']:<18}{r['pc']:>8}{r['mobile']:>9}{r['total']:>9}  {r['comp']:<3}"
                      + (f"{r['bid']:>10,}{r['value']:>9}" if a.bid else ''))
    print(f'[조회일 {today}] 검색량은 최근 30일, 입찰가는 모바일 중간값(최근 28일). "<10"은 합계에서 0 처리\n')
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
        new = not OUT.exists()
        with OUT.open('a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if new:
                w.writeheader()
            w.writerows(order + top)
        print(f'\n저장: {OUT.relative_to(ROOT)} (+{len(order) + len(top)}행)')


if __name__ == '__main__':
    main()
