#!/usr/bin/env python3
"""API 일별 호출 합계(세션 간 공유): index/api_usage.csv. 하루 경계는 한국 시간.

각 API 모듈(naver_api.py, datagokr_api.py)이 실제 요청을 보낼 때마다 1씩 더한다. 이 파일은 커밋하므로
다른 세션·새 컨테이너도 그날 이미 쓴 양을 안다(.cache 로그는 컨테이너가 바뀌면 사라진다).
사용: python scripts/api_usage.py   최근 7일 합계 표
"""
import csv, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
USAGE = ROOT / 'index' / 'api_usage.csv'
FIELDS = ['date', 'provider', 'service', 'calls', 'note']
KST = datetime.timezone(datetime.timedelta(hours=9))


def today():
    return datetime.datetime.now(KST).strftime('%Y-%m-%d')


def rows():
    if not USAGE.exists():
        return []
    return list(csv.DictReader(USAGE.open(encoding='utf-8-sig')))


def bump(provider, service, n=1, note=''):
    rs, d = rows(), today()
    for r in rs:
        if r['date'] == d and r['provider'] == provider and r['service'] == service:
            r['calls'] = str(int(r['calls']) + n)
            if note and note not in r['note']:
                r['note'] = (r['note'] + ' / ' + note).strip(' /')
            break
    else:
        rs.append({'date': d, 'provider': provider, 'service': service, 'calls': str(n), 'note': note})
    with USAGE.open('w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rs)


def used(provider, service, day=None):
    d = day or today()
    return sum(int(r['calls']) for r in rows() if r['date'] == d and r['provider'] == provider and r['service'] == service)


if __name__ == '__main__':
    since = (datetime.datetime.now(KST) - datetime.timedelta(days=6)).strftime('%Y-%m-%d')
    print(f'API 일별 호출 합계(최근 7일, {USAGE.relative_to(ROOT)})')
    for r in rows():
        if r['date'] >= since:
            print(f"  {r['date']} {r['provider']:<10} {r['service']:<28} {r['calls']:>6}회  {r['note']}")
