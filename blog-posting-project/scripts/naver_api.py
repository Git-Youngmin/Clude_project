#!/usr/bin/env python3
"""네이버 API 공통 모듈: 인증, 호출 기록(로그), 호출 간격·횟수 제한, 429 처리.
- 검색광고 API(검색량·입찰가): request()            환경변수 NAVER_AD_API_KEY / NAVER_AD_SECRET_KEY / NAVER_AD_CUSTOMER_ID
- NAVER API HUB(블로그 검색·검색어 트렌드): hub_request()  환경변수 NAVER_CLIENT_ID / NAVER_CLIENT_SECRET
  (api.ncloud-docs.com/docs/naver-api-hub-overview, 2026-10-04 확인: 주소 naverapihub.apigw.ntruss.com,
   헤더 X-NCP-APIGW-API-KEY-ID / X-NCP-APIGW-API-KEY. 한도: 검색 하루 25,000·월 775,000회, 트렌드 월 50,000회,
   키당 초당 50회, 초과 시 429. 월 한도의 50·80·100%에서 콘솔이 이메일 알림을 보낸다)
- **검색 API 제한 변경(2027-01-25 16:00 KST 적용, 네이버 클라우드 안내 메일 2026-12-24)**: 애플리케이션당 하루 5,000건·초당 20건,
  display 최대 20, start 최대 181, sort=date 미제공, total 최대 200(넘어도 200). 지역 검색의 display·start는 그대로(이 저장소는 안 씀).
  검색어 트렌드는 안내에 언급이 없다. 적용 시각 전에는 이전 값으로 동작한다. 값은 hub_spec(), 여러 쪽 조회는 hub_search()를 쓴다.
  환경변수 HUB_SPEC=new(또는 old)로 미리 시험할 수 있다
모든 네이버 API 호출은 이 모듈로만 한다.

사용(상태 확인):
  python scripts/naver_api.py --status     최근 24시간 호출 수, 마지막 429, 대기 중인지

호출 기준
- 공식(naver.github.io/searchad-apidoc, 2020-12-18 공지): 키워드 도구는 다른 기능보다 호출 속도 제한이 1/5~1/6 수준,
  계정과 IP 기준으로 잰다. 429가 오면 다른 기능보다 5~6배 길게 쉬고, 짧은 시간에 429가 계속 나면 최소 5분 이상
  모든 호출을 멈춘다. **정확한 허용 횟수는 공개되지 않았다.**
- 그래서 아래 LIMITS는 공식 수치가 아니라 보수적으로 정한 자체 기준이다. 429가 한 번이라도 나면 더 낮춘다.
- 로그: .cache/naver_api_log.jsonl (git 제외, 세션이 바뀌면 사라져도 된다: 제한은 분 단위라 세션 간에는 영향 없음)
"""
import base64, collections, datetime, hashlib, hmac, json, os, pathlib, sys, time
import urllib.error, urllib.parse, urllib.request

BASE = 'https://api.searchad.naver.com'
HUB = 'https://naverapihub.apigw.ntruss.com'
ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / '.cache' / 'naver_api_log.jsonl'
# 엔드포인트 묶음별 (최소 간격 초, 60초당 최대 호출 수). 자체 보수 기준
LIMITS = {'keywordstool': (2.0, 15), 'estimate': (1.0, 30), 'other': (1.0, 30),
          'hub_search': (0.25, 120), 'hub_trend': (0.5, 60)}   # HUB 공식 한도(초당 50회)보다 훨씬 낮게
KST = datetime.timezone(datetime.timedelta(hours=9))
HUB_CHANGE_AT = datetime.datetime(2027, 1, 25, 16, 0, tzinfo=KST)
# display: 한 번에 받는 수 / start_max: 조회 시작 위치 상한 / total_cap: 총 결과 수가 잘리는 값 / date_sort: 최신순 제공
HUB_OLD = {'display': 100, 'start_max': 1000, 'total_cap': None, 'date_sort': True}
HUB_NEW = {'display': 20, 'start_max': 181, 'total_cap': 200, 'date_sort': False}
COOLDOWN = 300      # 마지막 429 이후 모든 호출 중단 시간(초). 공식 가이드 "최소 5분"
RETRY_WAIT = 60     # 429 직후 한 번만 재시도하기 전 대기(초)


def group(uri):
    if uri.startswith('/search-trend'):
        return 'hub_trend'
    if uri.startswith('/search/'):
        return 'hub_search'
    if uri.startswith('/keywordstool'):
        return 'keywordstool'
    if 'estimate' in uri:
        return 'estimate'
    return 'other'


def creds():
    out = []
    for name in ('NAVER_AD_API_KEY', 'NAVER_AD_SECRET_KEY', 'NAVER_AD_CUSTOMER_ID'):
        v = os.environ.get(name, '').strip()
        if not v:
            sys.exit(f'환경변수 {name} 가 없습니다. 클라우드 환경 설정에 등록한 뒤 새 세션에서 실행하세요.')
        out.append(v)
    return tuple(out)


def _log_read(since):
    if not LOG.exists():
        return []
    rows = []
    for ln in LOG.read_text(encoding='utf-8').splitlines():
        try:
            r = json.loads(ln)
        except ValueError:
            continue
        if r.get('ts', 0) >= since:
            rows.append(r)
    return rows


def _log_write(uri, status, n):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(json.dumps({'ts': time.time(), 'group': group(uri), 'uri': uri, 'status': status, 'n': n},
                           ensure_ascii=False) + '\n')
    if status != 'neterr':
        try:
            import api_usage   # 세션 간 공유되는 일별 합계(index/api_usage.csv)
            api_usage.bump('naver', group(uri))
        except Exception:
            pass


def _throttle(uri):
    now = time.time()
    recent = _log_read(now - max(COOLDOWN, 60))
    last429 = max((r['ts'] for r in recent if r['status'] == 429), default=0)
    if now - last429 < COOLDOWN:
        sys.exit(f'대기 중: 마지막 429 이후 {int(now - last429)}초 지남. 공식 가이드에 따라 '
                 f'{int(COOLDOWN - (now - last429))}초 더 모든 호출을 멈춥니다.')
    gap, per_min = LIMITS[group(uri)]
    mine = [r['ts'] for r in recent if r['group'] == group(uri) and r['ts'] >= now - 60]
    wait = 0.0
    if mine:
        wait = max(wait, gap - (now - max(mine)))
    if len(mine) >= per_min:
        wait = max(wait, 60 - (now - min(mine)) + 0.5)
    if wait > 0:
        time.sleep(wait)


NET_WAITS = (3, 8)   # 연결 끊김·타임아웃 재시도 대기(초). 공공·국내 사이트 경유 연결이 간헐적으로 끊기는 일이 있었다


def _fetch_json(make_req, uri, n):
    """요청을 보내고 JSON을 돌려준다. 연결 끊김·타임아웃(응답을 읽는 중 포함)은 최대 3번까지 시도한다.
    HTTP 오류(4xx·5xx)는 재시도하지 않고 그대로 올려 보낸다(호출한 쪽이 429·401 등을 처리).
    make_req: 시도마다 새 요청을 만드는 함수(검색광고 서명의 타임스탬프를 새로 만들기 위해)"""
    last = None
    for i, wait in enumerate((0,) + NET_WAITS):
        if wait:
            print(f'  연결 끊김({last}): {wait}초 후 다시 시도 ({i + 1}/{len(NET_WAITS) + 1})', file=sys.stderr)
            time.sleep(wait)
        try:
            with urllib.request.urlopen(make_req(), timeout=30) as r:
                data = json.load(r)
                _log_write(uri, r.status, n)
                return data
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, OSError, ValueError) as e:
            _log_write(uri, 'neterr', n)
            last = getattr(e, 'reason', e)
    sys.exit(f'연결 실패({uri}): {last} — {len(NET_WAITS) + 1}번 시도했지만 실패. 잠시 뒤 다시 실행하고, '
             f'계속되면 네트워크 설정(허용 도메인)을 확인한다')


def _headers(method, uri, key, secret, customer):
    ts = str(round(time.time() * 1000))
    sig = base64.b64encode(hmac.new(secret.encode(), f'{ts}.{method}.{uri}'.encode(), hashlib.sha256).digest()).decode()
    return {'X-Timestamp': ts, 'X-API-KEY': key, 'X-Customer': customer, 'X-Signature': sig,
            'Content-Type': 'application/json; charset=UTF-8'}


def request(method, uri, query=None, body=None, n=1):
    """n: 이번 호출에 담긴 키워드 수(로그용)."""
    cred = creds()
    url = BASE + uri + ('?' + urllib.parse.urlencode(query) if query else '')
    data = json.dumps(body).encode() if body is not None else None
    for attempt in range(2):
        _throttle(uri) if attempt == 0 else None
        make = lambda: urllib.request.Request(url, data=data, method=method, headers=_headers(method, uri, *cred))
        try:
            return _fetch_json(make, uri, n)
        except urllib.error.HTTPError as e:
            _log_write(uri, e.code, n)
            # 오류 응답에 API 키가 그대로 들어오므로 출력 전에 가린다
            text = e.read().decode(errors='replace')[:300]
            for s in cred:
                text = text.replace(s, '***')
            if e.code == 429 and attempt == 0:
                print(f'  429(호출 과다): {RETRY_WAIT}초 쉬고 한 번만 다시 시도합니다', file=sys.stderr)
                time.sleep(RETRY_WAIT)
                continue
            if e.code == 429:
                sys.exit(f'429가 반복됩니다. 공식 가이드대로 {COOLDOWN // 60}분 이상 모든 호출을 멈춥니다(로그에 기록됨).')
            if e.code in (401, 403):
                sys.exit(f'인증 실패({e.code}): 키·비밀키·고객 ID를 확인하세요. '
                         f'비밀키가 바뀐 경우 광고주센터에서 재확인·재발급(2026-07-02 공지). 응답: {text}')
            sys.exit(f'API 오류 {e.code} ({uri}): {text}')
    return {}


def hub_creds():
    out = []
    for name in ('NAVER_CLIENT_ID', 'NAVER_CLIENT_SECRET'):
        v = os.environ.get(name, '').strip()
        if not v:
            sys.exit(f'환경변수 {name} 가 없습니다(NAVER API HUB). 클라우드 환경 설정에 등록한 뒤 새 세션에서 실행하세요.')
        out.append(v)
    return tuple(out)


def hub_request(method, uri, query=None, body=None, n=1):
    """NAVER API HUB 호출. 검색은 GET+query, 검색어 트렌드는 POST+body(JSON)."""
    cid, secret = hub_creds()
    url = HUB + uri + ('?' + urllib.parse.urlencode(query) if query else '')
    h = {'X-NCP-APIGW-API-KEY-ID': cid, 'X-NCP-APIGW-API-KEY': secret}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        h['Content-Type'] = 'application/json'
    for attempt in range(2):
        _throttle(uri) if attempt == 0 else None
        make = lambda: urllib.request.Request(url, data=data, method=method, headers=h)
        try:
            return _fetch_json(make, uri, n)
        except urllib.error.HTTPError as e:
            _log_write(uri, e.code, n)
            text = e.read().decode(errors='replace')[:300].replace(cid, '***').replace(secret, '***')
            if e.code == 429 and attempt == 0:
                print(f'  429(호출 한도): {RETRY_WAIT}초 쉬고 한 번만 다시 시도합니다', file=sys.stderr)
                time.sleep(RETRY_WAIT)
                continue
            if e.code == 429:
                sys.exit('429가 반복됩니다(하루·월 한도 초과일 수 있음). 콘솔의 사용량을 확인하세요. 5분간 호출을 멈춥니다.')
            if e.code == 401:
                sys.exit(f'인증 실패(401): Client ID·Secret 또는 애플리케이션의 API 권한을 확인하세요. 응답: {text}')
            sys.exit(f'API HUB 오류 {e.code} ({uri}): {text}')
    return {}


def hub_spec(now=None):
    """지금 적용되는 검색 API 제한."""
    forced = os.environ.get('HUB_SPEC', '').strip()
    if forced in ('old', 'new'):
        return HUB_NEW if forced == 'new' else HUB_OLD
    return HUB_NEW if (now or datetime.datetime.now(KST)) >= HUB_CHANGE_AT else HUB_OLD


def hub_window():
    """검색 API로 볼 수 있는 결과의 끝 위치(이전 1,000개, 새 기준 200개)."""
    spec = hub_spec()
    return spec['total_cap'] or spec['start_max']


def hub_truncated(total):
    """볼 수 있는 범위 밖에 결과가 더 있을 수 있는지. 새 기준은 total이 200에서 잘리므로 200이면 더 있다고 본다."""
    cap = hub_spec()['total_cap']
    return total >= cap if cap else total > hub_window()


def hub_pages(uri, query, sort='sim', want=1000):
    """제한에 맞춰 나눠 조회하며 (시작 위치, 응답)을 차례로 돌려준다. want개까지만 본다(찾으면 호출한 쪽에서 멈춘다)."""
    spec, start = hub_spec(), 1
    last = min(want, hub_window())
    while True:
        res = hub_request('GET', uri, query={'query': query, 'display': spec['display'], 'start': start,
                                             'sort': sort, 'format': 'json'})
        yield start, res
        nxt = start + spec['display']
        if not res.get('items') or nxt > min(res.get('total', 0), last, spec['start_max']):
            return
        start = nxt


def hub_search(uri, query, sort='sim', want=100):
    """검색 결과를 want개까지 모아 {'total', 'items'}로 돌려준다."""
    total, items = 0, []
    for start, res in hub_pages(uri, query, sort, want):
        if start == 1:
            total = res.get('total', 0)
        items += res.get('items', [])
    return {'total': total, 'items': items[:want]}


def status():
    now = time.time()
    rows = _log_read(now - 86400)
    c = collections.Counter((r['group'], r['status']) for r in rows)
    kw = collections.Counter(r['group'] for r in rows)
    nsum = collections.Counter()
    for r in rows:
        nsum[r['group']] += r.get('n', 1)
    print(f'최근 24시간 호출 (로그: {LOG.relative_to(ROOT)})')
    if not rows:
        print('  기록 없음')
    for g in kw:
        detail = ', '.join(f'{s}:{k}' for (gg, s), k in sorted(c.items(), key=str) if gg == g)
        print(f'  {g}: {kw[g]}회 (키워드 {nsum[g]}개) [{detail}]  자체 기준 {LIMITS[g][0]}초 간격·분당 {LIMITS[g][1]}회')
    last429 = max((r['ts'] for r in rows if r['status'] == 429), default=0)
    if last429:
        left = COOLDOWN - (now - last429)
        when = datetime.datetime.fromtimestamp(last429).strftime('%m-%d %H:%M:%S')
        print(f'  마지막 429: {when} → ' + (f'{int(left)}초 더 대기' if left > 0 else '대기 끝'))
    else:
        print('  429 없음')


if __name__ == '__main__':
    if '--status' in sys.argv:
        status()
    else:
        print(__doc__)
