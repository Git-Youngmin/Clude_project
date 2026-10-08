#!/usr/bin/env python3
"""공공데이터포털(apis.data.go.kr) 호출 공통 모듈: 호출 기록·간격 제한·일일 자체 상한.

- 키: 환경변수 DATA_GO_KR_KEY. 포털의 Encoding 키(%가 들어 있음)이므로 URL에 그대로 붙인다(다시 인코딩하면 '등록되지 않은 서비스키' 오류)
- 기록: 일별 합계는 index/api_usage.csv(저장소에 커밋 → 다른 세션·새 컨테이너도 오늘 사용량을 안다),
  호출 단위 상세는 .cache/datagokr_api_log.jsonl(커밋 안 함). 하루 경계는 한국 시간. 파일을 바꾼 턴에 커밋·푸시한다
- 간격: 호출 사이 최소 0.3초(초당 약 3건, 문서 한도 30 tps보다 훨씬 낮게). 여러 스크립트를 동시에 돌리지 않는다
- 일일 자체 상한: 서비스당 DAILY_CAP회. 포털의 실제 일일 트래픽(개발계정은 보통 10,000회, 서비스별 확인 필요)은
  마이페이지 > 활용신청 상세에서 확인해 CAPS에 반영한다. 상한에 닿으면 호출하지 않고 멈춘다
- 재시도: 네트워크 끊김(프록시 연결 끊김 등)만 최대 4번, 3·6·9·12초 대기. HTTP 오류는 재시도하지 않는다

사용:
  python scripts/datagokr_api.py --status         오늘(한국 시간) 서비스별 호출 수와 남은 자체 상한
  from datagokr_api import get                    get('nonPaymentDamtInfoService', 'getNonPaymentItemClcdList', pageNo=1, numOfRows=300)
"""
import datetime, json, os, pathlib, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / '.cache' / 'datagokr_api_log.jsonl'
USAGE = ROOT / 'index' / 'api_usage.csv'
FIELDS = ['date', 'provider', 'service', 'calls', 'note']
BASE = 'https://apis.data.go.kr/B551182/'
GAP = 0.3
DAILY_CAP = 1000                      # 서비스당 자체 상한(포털 실제 한도 확인 전 보수적으로)
CAPS = {}                             # 서비스별로 따로 정하면 여기에 {'서비스명': 회수}
KST = datetime.timezone(datetime.timedelta(hours=9))
_last = [0.0]


def _today():
    return datetime.datetime.now(KST).strftime('%Y-%m-%d')


def _rows():
    if not LOG.exists():
        return []
    out = []
    for line in LOG.read_text(encoding='utf-8').splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def _usage_rows():
    import csv
    if not USAGE.exists():
        return []
    return list(csv.DictReader(USAGE.open(encoding='utf-8-sig')))


def _bump(service, n=1, note=''):
    import csv
    rows, d = _usage_rows(), _today()
    for r in rows:
        if r['date'] == d and r['provider'] == 'data.go.kr' and r['service'] == service:
            r['calls'] = str(int(r['calls']) + n)
            if note and note not in r['note']:
                r['note'] = (r['note'] + ' / ' + note).strip(' /')
            break
    else:
        rows.append({'date': d, 'provider': 'data.go.kr', 'service': service, 'calls': str(n), 'note': note})
    with USAGE.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


def used_today(service):
    d = _today()
    return sum(int(r['calls']) for r in _usage_rows() if r['date'] == d and r['provider'] == 'data.go.kr' and r['service'] == service)


def _log(service, op, code):
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open('a', encoding='utf-8') as f:
        f.write(json.dumps({'day': _today(), 'ts': datetime.datetime.now(KST).isoformat(timespec='seconds'),
                            'service': service, 'op': op, 'code': code}, ensure_ascii=False) + '\n')


def get(service, op, **params):
    """JSON 응답(dict)을 돌려준다. 자체 상한에 닿으면 SystemExit."""
    key = os.environ.get('DATA_GO_KR_KEY')
    if not key:
        sys.exit('DATA_GO_KR_KEY 환경변수가 없습니다(키를 채팅에 붙여넣지 말고 환경 설정에 넣으세요)')
    cap = CAPS.get(service, DAILY_CAP)
    if used_today(service) >= cap:
        sys.exit(f'{service}: 오늘 자체 상한 {cap}회에 닿아 멈춥니다(한국 시간 자정 이후 다시). --status로 확인')
    q = '&'.join(f'{k}={v}' for k, v in params.items())
    url = f'{BASE}{service}/{op}?ServiceKey={key}&_type=json' + (f'&{q}' if q else '')
    for i in range(5):
        wait = GAP - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        out = subprocess.run(['curl', '-sS', '--max-time', '60', '-w', '\n%{http_code}', url],
                             capture_output=True, text=True).stdout
        body, _, code = out.rpartition('\n')
        if code in ('', '000'):
            _log(service, op, 'neterr')
            if i < 4:
                time.sleep(3 * (i + 1))
                continue
            sys.exit(f'{service}/{op}: 네트워크 연결이 계속 끊깁니다. 잠시 뒤 다시 실행하세요')
        _log(service, op, code)
        _bump(service)
        try:
            return json.loads(body)
        except ValueError:
            sys.exit(f'{service}/{op}: HTTP {code}, JSON 아님: {body[:200]}')


def status():
    d = _today()
    rows = [r for r in _usage_rows() if r['date'] == d and r['provider'] == 'data.go.kr']
    print(f'오늘({d}, 한국 시간) 공공데이터포털 호출 (일별 합계: {USAGE.relative_to(ROOT)}, 세션 간 공유)')
    if not rows:
        print('  기록 없음')
    for r in rows:
        cap = CAPS.get(r['service'], DAILY_CAP)
        n = int(r['calls'])
        print(f"  {r['service']}: {n}회 / 자체 상한 {cap}회 · 남음 {cap - n}회" + (f"  ({r['note']})" if r['note'] else ''))
    print('  포털 실제 일일 한도는 마이페이지 > 활용신청 상세에서 확인(미확인이면 자체 상한만 지킨다)')


if __name__ == '__main__':
    if '--status' in sys.argv:
        status()
    else:
        print(__doc__)
