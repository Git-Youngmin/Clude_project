#!/usr/bin/env python3
"""네이버 검색광고 API 키워드 도구(GET /keywordstool)로 월간 검색량을 조회한다. (표준 라이브러리만 사용)

사용:
  python scripts/keyword_volume.py 키워드1 키워드2 ... [--related 20] [--save]
  - 한 번에 최대 5개(API 제한). 더 많으면 5개씩 나눠 간격을 두고 호출한다
  - --related N : 함께 나온 연관 키워드를 검색량 순으로 N개까지 출력(기본 0)
  - --save      : 결과를 index/keyword_volume.csv에 조회일과 함께 추가

필요한 환경변수(클라우드 환경 설정에 등록, 저장소에 넣지 않는다):
  NAVER_AD_API_KEY(액세스라이선스) NAVER_AD_SECRET_KEY(비밀키) NAVER_AD_CUSTOMER_ID(고객 ID)

공식 규칙(naver.github.io/searchad-apidoc, 2026-10-04 확인):
  - 도메인 api.searchad.naver.com, 헤더 X-Timestamp/X-API-KEY/X-Customer/X-Signature
  - 서명 = base64(HMAC-SHA256(비밀키, "{timestamp}.{METHOD}.{uri}"))
  - 검색량은 최근 30일 PC·모바일 합계, 10 미만은 "<10"으로 온다
  - 키워드 도구는 다른 기능보다 호출 속도 제한이 1/5~1/6 수준. 429가 오면 오래 쉬고,
    짧은 시간에 429가 계속 나면 최소 5분 이상 모든 호출을 멈춘다 (2020-12-18 공지)
"""
import argparse, base64, csv, datetime, hashlib, hmac, json, os, pathlib, sys, time
import urllib.error, urllib.parse, urllib.request

BASE = 'https://api.searchad.naver.com'
URI = '/keywordstool'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / 'index' / 'keyword_volume.csv'
COLS = ['date', 'keyword', 'pc', 'mobile', 'total', 'comp', 'hint']
GAP = 2.0          # 5개 묶음 사이 간격(초)
BACKOFF = 60       # 429 첫 대기(초). 공식 가이드: 다른 기능보다 5~6배 길게


def env(name):
    v = os.environ.get(name, '').strip()
    if not v:
        sys.exit(f'환경변수 {name} 가 없습니다. 클라우드 환경 설정에 등록한 뒤 새 세션에서 실행하세요.')
    return v


def headers(key, secret, customer):
    ts = str(round(time.time() * 1000))
    sig = base64.b64encode(hmac.new(secret.encode(), f'{ts}.GET.{URI}'.encode(), hashlib.sha256).digest()).decode()
    return {'X-Timestamp': ts, 'X-API-KEY': key, 'X-Customer': customer, 'X-Signature': sig,
            'Content-Type': 'application/json; charset=UTF-8'}


def call(hints, cred):
    q = urllib.parse.urlencode({'hintKeywords': ','.join(hints), 'showDetail': 1})
    for attempt in range(3):
        req = urllib.request.Request(f'{BASE}{URI}?{q}', headers=headers(*cred))
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r).get('keywordList', [])
        except urllib.error.HTTPError as e:
            # 오류 응답에 API 키가 그대로 들어오므로 출력 전에 가린다
            body = e.read().decode(errors='replace')[:300]
            for secret in cred:
                body = body.replace(secret, '***')
            if e.code == 429 and attempt < 2:
                wait = BACKOFF * (attempt + 1)
                print(f'  429(호출 과다): {wait}초 대기 후 재시도', file=sys.stderr)
                time.sleep(wait)
                continue
            if e.code == 429:
                sys.exit('429가 반복됩니다. 공식 가이드대로 최소 5분 이상 모든 호출을 멈추고 나중에 다시 하세요.')
            if e.code in (401, 403):
                sys.exit(f'인증 실패({e.code}): 키·비밀키·고객 ID를 확인하세요. '
                         f'비밀키가 바뀐 경우 광고주센터에서 재확인·재발급(2026-07-02 공지). 응답: {body}')
            sys.exit(f'API 오류 {e.code}: {body}')
    return []


def num(v):
    """'<10'은 5로 근사하지 않고 0으로 합산하되 표시는 원문 유지."""
    return int(v) if str(v).isdigit() else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='+')
    ap.add_argument('--related', type=int, default=0)
    ap.add_argument('--save', action='store_true')
    a = ap.parse_args()
    cred = (env('NAVER_AD_API_KEY'), env('NAVER_AD_SECRET_KEY'), env('NAVER_AD_CUSTOMER_ID'))

    # API는 키워드 안의 공백을 받지 않으므로 붙여서 조회한다(네이버 검색량도 띄어쓰기 무시 기준)
    kws = list(dict.fromkeys(k.replace(' ', '') for k in a.keywords if k.strip()))
    today = datetime.date.today().isoformat()
    rows, related = [], {}
    for i in range(0, len(kws), 5):
        batch = kws[i:i + 5]
        if i:
            time.sleep(GAP)
        for it in call(batch, cred):
            k = it.get('relKeyword', '')
            pc, mo = it.get('monthlyPcQcCnt', ''), it.get('monthlyMobileQcCnt', '')
            row = {'date': today, 'keyword': k, 'pc': pc, 'mobile': mo, 'total': num(pc) + num(mo),
                   'comp': it.get('compIdx', ''), 'hint': 'Y' if k in batch else 'N'}
            (rows.append(row) if k in batch else related.setdefault(k, row))

    print(f'[조회일 {today}] 최근 30일 검색량 (네이버 검색광고 키워드 도구, "<10"은 합계에서 0 처리)\n')
    print(f"{'키워드':<20}{'PC':>9}{'모바일':>9}{'합계':>9}  경쟁")
    found = {r['keyword'] for r in rows}
    for r in rows:
        print(f"{r['keyword']:<20}{r['pc']:>9}{r['mobile']:>9}{r['total']:>9}  {r['comp']}")
    for k in kws:
        if k not in found:
            print(f'{k:<20}  (결과 없음: 검색량이 매우 적거나 API가 인식하지 못한 키워드)')
    top = sorted(related.values(), key=lambda r: -r['total'])[:a.related]
    if top:
        print(f'\n연관 키워드 상위 {len(top)}개')
        for r in top:
            print(f"{r['keyword']:<20}{r['pc']:>9}{r['mobile']:>9}{r['total']:>9}  {r['comp']}")

    if a.save:
        new = not OUT.exists()
        with OUT.open('a', encoding='utf-8-sig' if new else 'utf-8', newline='') as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            if new:
                w.writeheader()
            w.writerows(rows + top)
        print(f'\n저장: {OUT.relative_to(ROOT)} (+{len(rows) + len(top)}행)')


if __name__ == '__main__':
    main()
