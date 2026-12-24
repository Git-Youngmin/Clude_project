#!/usr/bin/env python3
"""키워드 지표 vs 실제 조회수 보정: 어떤 지표가 조회수를 설명하는지 순위상관(스피어만)으로 본다.

사용:
  python scripts/calibrate.py [--date 2026-10-06] [--time 미상]   (기본: views_snapshots.csv의 가장 최근 날짜·시각)

입력
- index/calibration.csv : 글별 키워드 지표(발행 전 값이 가장 좋다)와 발행일, views_key(조회수 화면 제목 앞부분)
- index/views_snapshots.csv : 사용자가 준 조회수 순위 화면 기록(date,time,rank,title_head,views,note)
주의: 표본이 20편 미만이면 방향만 본다. 부분일(오후 2시 등) 스냅샷과 전일 스냅샷은 섞지 않는다.
"""
import argparse, csv, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
METRICS = ['golden', 'total', 'bid', 'monthly_posts']


def read(p):
    return list(csv.DictReader(open(ROOT / p, encoding='utf-8-sig')))


def rank(v):
    s = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(s):                      # 동점은 평균 순위
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]:
            j += 1
        for k in range(i, j + 1):
            r[s[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x, y):
    a, b = rank(x), rank(y)
    n = len(x)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    va = sum((p - ma) ** 2 for p in a) ** .5
    vb = sum((q - mb) ** 2 for q in b) ** .5
    return round(cov / (va * vb), 2) if va and vb else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--date')
    ap.add_argument('--time')
    a = ap.parse_args()
    snaps = read('index/views_snapshots.csv')
    date = a.date or max(s['date'] for s in snaps)
    times = [s['time'] for s in snaps if s['date'] == date]
    tm = a.time or times[-1]
    cur = [s for s in snaps if s['date'] == date and s['time'] == tm]
    cal = read('index/calibration.csv')
    rows = []
    for c in cal:
        hit = [s for s in cur if s['title_head'].startswith(c['views_key'])]
        if not hit or not c['published']:
            continue
        days = (datetime.date.fromisoformat(date) - datetime.date.fromisoformat(c['published'])).days
        if days < 0:
            continue                          # 아직 발행 전인 글은 제외
        rows.append((c, int(hit[0]['views']), days))
    print(f'스냅샷 {date} {tm} · 매칭 {len(rows)}편 (조회수는 순위 화면에 보인 글만)')
    print(f"{'글':<12}{'조회수':>6}{'경과일':>6}{'검색량':>8}{'입찰가':>8}{'월발행':>7}{'황금':>6}  의도")
    for c, v, d in sorted(rows, key=lambda x: -x[1]):
        print(f"{c['views_key'][:11]:<12}{v:>6}{d:>6}{c['total']:>8}{c['bid']:>8}{c['monthly_posts']:>7}{c['golden']:>6}  {c['intent']}")
    if len(rows) >= 5:
        views = [v for _, v, _ in rows]
        def corr(m):                          # 값이 빈 글(검색 API 제한 뒤 기록)은 그 지표에서만 뺀다
            pairs = [(float(c[m]), v) for (c, _, _), v in zip(rows, views) if c[m]]
            return spearman([x for x, _ in pairs], [y for _, y in pairs]) if len(pairs) >= 2 else '-'
        print('\n순위상관(조회수와): ' + ' · '.join(f"{m} {corr(m)}" for m in METRICS))
        print(f'표본 {len(rows)}편' + (' (20편 미만이라 방향만 참고)' if len(rows) < 20 else ''))


if __name__ == '__main__':
    main()
