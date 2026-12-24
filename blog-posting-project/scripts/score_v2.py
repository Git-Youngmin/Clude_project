#!/usr/bin/env python3
"""주제 점수 v0: 기대수익 지수(EV index) = 수요 x 단가 x 유형 x 시즌 x 시리즈 x 자료난이도. 미검증 사전지식 기반.

목표(장기): 실제 조회수, 광고 단가(애드포스트 1,000회당 수익), 키워드 지표, 상호작용(수요 x 단가, 유형 x 지속성)을
합쳐 '발행 후 일정 기간 누적 기대수익'을 예측하는 점수로 보정한다. 지금은 표본이 적어 가중치를 사전지식으로 둔다.

사용:
  python scripts/score_v2.py                    후보 목록(score_overrides.json)을 점수순으로 출력
  python scripts/score_v2.py 키워드1 키워드2    지정 키워드만
  python scripts/score_v2.py --fit              발행한 글(calibration.csv)에 점수를 적용해 조회수와 순위상관 확인(기존 지표와 비교)
입력: index/keyword_research.csv(키워드별 최신 행), index/score_params.json, index/score_overrides.json
"""
import argparse, csv, datetime, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLICK = CLASS = None
SAT_ON = True


def read(p):
    return list(csv.DictReader(open(ROOT / p, encoding='utf-8-sig')))


def num(x, d=0.0):
    try:
        return float(str(x).replace(',', ''))
    except Exception:
        return d


def month_of(txt):
    try:
        return int(str(txt).replace('월', ''))
    except Exception:
        return 0


CLASS = None   # 분류 계수 C(조회수 기반, 소급 2차 표본)
CLICK = None   # main()의 후보 목록에서만 클릭 모델을 켠다. --fit/--log(이미 발행된 글의 조회수 보정)는 같은 클릭 데이터로 만든 항이라 끈다(오염 방지)


def _pdate(x):
    x = str(x).replace(' ', '').rstrip('.')
    for sep in ('-', '.'):
        t = x.split(sep)
        if len(t) == 3 and all(i.isdigit() for i in t):
            return datetime.date(int(t[0]), int(t[1]), int(t[2]))
    return None


def click_model(P):
    """분류별 클릭률 배수 m(수축)과 반영 비중 w를 돌려준다. 클릭 관측이 없으면 None."""
    # 구간 끝은 노출수가 있는 날뿐 아니라 수익이 기록된 날까지 본다(노출수 화면을 못 받은 날에도 광고는 게재됐다. 2026-11-01 보정)
    ads = [r for r in read('index/adpost_daily.csv') if num(r.get('impressions')) > 0 or num(r.get('revenue')) > 0]
    if not ads:
        return None
    start, end = min(r['date'] for r in ads), max(r['date'] for r in ads)
    s0, e0 = datetime.date.fromisoformat(start), datetime.date.fromisoformat(end)
    cat = {r['file']: r['category'] for r in read('index/category_map.csv')}
    ad_days, clicks = {}, {}
    for r in read('index/published.csv'):
        d = _pdate(r['date'])
        g = cat.get(r['file'])
        if not d or not g or d > e0:
            continue
        ad_days[g] = ad_days.get(g, 0) + (e0 - max(d, s0)).days + 1
    n = 0
    for r in read('index/adpost_content.csv'):
        if r['kind'] == '클릭' and r['file']:
            g = cat.get(r['file'])
            if g:
                clicks[g] = clicks.get(g, 0) + 1
                n += 1
    tot_days = sum(ad_days.values())
    if not n or not tot_days:
        return None
    p0 = n / tot_days
    prior = P.get('click_prior', 5)
    m = {g: ((clicks.get(g, 0) + prior) / (days + prior / p0)) / p0 for g, days in ad_days.items()}
    w = P.get('click_w_max', 0.5) * n / (n + P.get('click_n0', 90))
    return dict(m=m, w=w, n=n, clicks=clicks, days=ad_days, start=start, end=end)


def class_model(P):
    """소급 점검 2차(calibration_retro2.csv)의 분류별 일평균 조회수로 분류 계수의 배수 m(수축)과 비중 w를 만든다."""
    try:
        rows = [r for r in read('index/calibration_retro2.csv') if num(r['경과일(9/30까지)']) >= P.get('class_min_age', 10)]
    except FileNotFoundError:
        return None
    if not rows:
        return None
    allm = sum(num(r['일평균']) for r in rows) / len(rows)
    k = P.get('class_k', 5)
    g = {}
    for r in rows:
        g.setdefault(r['분류'], []).append(num(r['일평균']))
    m = {c: (len(v) * (sum(v) / len(v)) + k * allm) / ((len(v) + k) * allm) for c, v in g.items()}
    return dict(m=m, w=P.get('class_w', 0.5), n=len(rows), allm=allm, cnt={c: len(v) for c, v in g.items()})


def components(r, P, ov, kw, now_month):
    d = min(num(r.get('naver_month') or r.get('monthly_posts')), P['demand_cap']) / P['demand_cap']
    D = d ** P['exp_demand']
    Pr = min(num(r['bid']) / P['price_ref'], 1.0) ** P['exp_price']
    V = min(num(r['total']) / P['volume_ref'], 1.0) ** P['exp_volume']
    T = P['type_factor'].get(r.get('intent') or '', 0.8)
    sea = num(r.get('season'), 1.0)
    pk = month_of(r.get('peak_month'))
    near = pk and (pk == now_month or pk == now_month % 12 + 1)
    Se = 1 + P['season_weight'] * (sea - 1) if near else 1.0
    tr = max(0.5, min(2.0, 1 + num(r.get('trend_pct')) / 100)) ** P['trend_exp']
    S = ov.get('series', {}).get(kw, 1.0)
    E = ov.get('effort', {}).get(kw, 1.0)
    O = ov.get('overlap', {}).get(kw, 1.0)
    K = 1.0
    if CLICK:
        g = ov.get('click_group', {}).get(kw)
        K = CLICK['m'].get(g, 1.0) ** CLICK['w'] if g else 1.0
    C = 1.0
    if CLASS:
        g2 = ov.get('click_group', {}).get(kw)
        C = CLASS['m'].get(g2, 1.0) ** CLASS['w'] if g2 else 1.0
    Q = 1.0
    sat = num(r.get('saturation'), 0.0)
    if SAT_ON and sat > 0 and P.get('exp_saturation'):
        s = min(max(sat, P.get('sat_floor', 2)), P.get('sat_cap', 200))
        Q = (P.get('sat_ref', 10) / s) ** P['exp_saturation']
    score = D * Pr * V * T * Se * tr * S * E * O * K * C * Q
    old = score / (C * Q) * (d ** P.get('exp_demand_prev', P['exp_demand'])) / D if D else score
    return dict(D=D, P=Pr, V=V, T=T, Se=Se, Tr=tr, S=S, E=E, O=O, K=K, C=C, Q=Q, score=score, old=old)


MEASURED = ('naver_month', 'saturation')   # 검색 API 새 제한(2027-01-25) 뒤에는 빈 칸으로 쌓이는 지표


def median(values):
    s = sorted(values)
    n = len(s)
    return (s[(n - 1) // 2] + s[n // 2]) / 2 if n else 0.0


def fill_missing(history):
    """키워드별 최신 행. 월발행·포화도가 비었으면 같은 키워드의 마지막 측정값('*'), 그것도 없으면
    전체 측정값의 중앙값('~')을 넣는다. 빈 값을 0으로 두면 수요 항이 0이 되어 점수가 사라진다."""
    out, seen = {}, {}
    medians = {f: median([num(r[f]) for r in history if r.get(f)]) for f in MEASURED}
    for r in history:                               # 날짜순 파일이라 뒤 행이 최신
        k = r['keyword'].replace(' ', '')
        out[k] = dict(r)
        seen.setdefault(k, {}).update({f: r[f] for f in MEASURED if r.get(f)})
    for k, r in out.items():
        r['_mark'] = ''
        for f in MEASURED:
            if not r.get(f):
                r[f] = seen[k].get(f) or str(medians[f])
                r['_mark'] = '*' if seen[k].get(f) and r['_mark'] != '~' else '~'
    return out


def latest_rows():
    return fill_missing(read('index/keyword_research.csv'))


def monthly_or_median(c, cal):
    """발행 글의 월발행. 비어 있으면(새 제한 뒤 기록) 다른 글의 중앙값으로 점수를 계산한다."""
    return c['monthly_posts'] or str(median([num(x['monthly_posts']) for x in cal if x['monthly_posts']]))


def spearman_known(xs, ys):
    """값이 빈 글은 빼고 순위상관."""
    pairs = [(float(x), y) for x, y in zip(xs, ys) if x not in ('', None)]
    return spearman([x for x, _ in pairs], [y for _, y in pairs]) if len(pairs) >= 2 else 0.0


def rank(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]:
            j += 1
        for k in range(i, j + 1):
            r[s[k]] = (i + j) / 2
        i = j + 1
    return r


def spearman(x, y):
    a, b = rank(x), rank(y); n = len(x)
    ma, mb = sum(a) / n, sum(b) / n
    cov = sum((p - ma) * (q - mb) for p, q in zip(a, b))
    va = sum((p - ma) ** 2 for p in a) ** .5; vb = sum((q - mb) ** 2 for q in b) ** .5
    return round(cov / (va * vb), 2) if va and vb else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='*')
    ap.add_argument('--fit', action='store_true')
    ap.add_argument('--log', action='store_true', help='모든 스냅샷에 대해 지표별 순위상관을 계산해 index/calibration_log.csv에 저장')
    ap.add_argument('--no-click', action='store_true', help='클릭 가능성 항 K를 끄고 계산')
    ap.add_argument('--no-sat', action='store_true', help='경쟁(포화도) 항 Q를 끄고 계산')
    ap.add_argument('--no-class', action='store_true', help='분류 계수 C와 보정판 수요 지수를 끄지는 않고 C만 끈다(수요 지수는 score_params.json)')
    ap.add_argument('--month', type=int)
    ap.add_argument('--date'); ap.add_argument('--time')
    a = ap.parse_args()
    P = json.load(open(ROOT / 'index/score_params.json', encoding='utf-8'))
    ov = json.load(open(ROOT / 'index/score_overrides.json', encoding='utf-8'))
    now_month = a.month or (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).month
    if a.log:
        return log_all(P, ov, now_month)
    if a.fit:
        return fit(P, ov, a, now_month)
    global CLICK, CLASS, SAT_ON
    SAT_ON = not a.no_sat
    CLICK = None if a.no_click else click_model(P)
    CLASS = None if a.no_class else class_model(P)
    kws = a.keywords or ov['candidates']
    rows = latest_rows(); res = []
    for k in kws:
        r = rows.get(k.replace(' ', ''))
        if not r:
            print(f'- {k}: keyword_research.csv에 없음(먼저 keyword_research.py로 조회)'); continue
        c = components(r, P, ov, k, now_month)
        res.append((k, r, c))
    if not res:
        return
    top = max(c['score'] for _, _, c in res)
    top_old = max(c['old'] for _, _, c in res)
    print(f"기회점수(2026-10-10 보정판, 미검증, 상대값. 최고=100) · 기준월 {now_month}월")
    if CLASS:
        ms = ' / '.join(f"{g} {CLASS['m'][g]:.2f}배(n={CLASS['cnt'][g]})" for g in sorted(CLASS['m'], key=lambda x: -CLASS['m'][x]))
        print(f"  분류 계수 C: 반영 지수 {CLASS['w']} (9월 발행 글 {CLASS['n']}편의 일평균 조회수, 수축 후 배수): {ms}. 그 외 분류 1.00배. 수요 지수 {P['exp_demand']}(보정 전 {P.get('exp_demand_prev')})")
    print(f"{'키워드':<14}{'점수':>4} {'수요':>5}{'단가':>5}{'검색':>5}{'유형':>5}{'시즌':>5}{'추세':>5}{'시리즈':>6}{'난이도':>6}{'겹침':>5}{'클릭':>6}{'분류':>6}{'경쟁':>6}{'보정전':>6}  포화도/입찰가/검색량/월발행")
    if CLICK:
        ms = ' / '.join(f"{g} {CLICK['m'][g]:.2f}배" for g in sorted(CLICK['m'], key=lambda x: -CLICK['m'][x]) if CLICK['clicks'].get(g))
        print(f"  클릭 항 K: 반영 비중 w={CLICK['w']:.3f} (클릭 {CLICK['n']}건 관측, {CLICK['start']}~{CLICK['end']}). 분류별 클릭률 배수(수축 후): {ms}. 그 외 분류 1.00배")
    for k, r, c in sorted(res, key=lambda x: -x[2]['score']):
        print(f"{k:<14}{100*c['score']/top:>5.0f} {c['D']:>5.2f}{c['P']:>5.2f}{c['V']:>5.2f}{c['T']:>5.1f}{c['Se']:>5.2f}{c['Tr']:>5.2f}{c['S']:>6.2f}{c['E']:>6.2f}{c['O']:>5.2f}{c['K']:>6.3f}{c['C']:>6.2f}{c['Q']:>6.2f}{100*c['old']/top_old:>6.0f}  {num(r.get('saturation')):.1f}/{num(r['bid']):,.0f}/{num(r['total']):,.0f}/{num(r.get('naver_month')):,.0f}{r['_mark']}")
    if any(r['_mark'] for _, r, _ in res):
        print("  * 월발행·포화도는 마지막으로 잰 값  ~ 잰 적이 없어 전체 중앙값(검색 API 제한 때문에 새로 잴 수 없음)")


def fit(P, ov, a, now_month):
    snaps = read('index/views_snapshots.csv')
    date = a.date or max(s['date'] for s in snaps)
    tm = a.time or [s['time'] for s in snaps if s['date'] == date][-1]
    cur = [s for s in snaps if s['date'] == date and s['time'] == tm]
    rows = []
    cal = read('index/calibration.csv')
    for c in cal:
        hit = [s for s in cur if s['title_head'].startswith(c['views_key'])]
        if not hit or not c['published']:
            continue
        days = (datetime.date.fromisoformat(date) - datetime.date.fromisoformat(c['published'])).days
        if days < 0:
            continue
        r = dict(bid=c['bid'], total=c['total'], monthly_posts=monthly_or_median(c, cal), intent=c['intent'])
        sc = components(r, P, ov, c['keyword'], now_month)['score']
        rows.append((c, int(hit[0]['views']), days, sc))
    print(f'스냅샷 {date} {tm} · 매칭 {len(rows)}편')
    if len(rows) < 5:
        print('표본이 5편 미만이라 계산하지 않음'); return
    views = [v for _, v, _, _ in rows]
    print('순위상관(조회수와): v0 %s · 입찰가 %s · 월발행 %s' % (
        spearman([s for *_, s in rows], views),
        spearman([float(c['bid']) for c, *_ in rows], views),
        spearman_known([c['monthly_posts'] for c, *_ in rows], views)))
    print('주의: v0는 사전지식 가중치이고 이 표본은 20편 미만이라 방향만 본다. 경과일이 다른 글이 섞여 있다.')


def log_all(P, ov, now_month):
    """스냅샷마다 지표별 순위상관(조회수, 일 평균 조회수)을 계산해 누적 기록한다. 같은 날짜·시각은 덮어쓴다."""
    snaps = read('index/views_snapshots.csv')
    cal = read('index/calibration.csv')
    keys = sorted({(s['date'], s['time']) for s in snaps})
    out = []
    for date, tm in keys:
        cur = [s for s in snaps if s['date'] == date and s['time'] == tm]
        rows = []
        for c in cal:
            hit = [s for s in cur if s['title_head'].startswith(c['views_key'])]
            if not hit or not c['published']:
                continue
            days = (datetime.date.fromisoformat(date) - datetime.date.fromisoformat(c['published'])).days
            if days < 0:
                continue
            r = dict(bid=c['bid'], total=c['total'], monthly_posts=monthly_or_median(c, cal), intent=c['intent'])
            rows.append((c, int(hit[0]['views']), days, components(r, P, ov, c['keyword'], now_month)['score']))
        if len(rows) < 5:
            continue
        v = [x[1] for x in rows]
        vd = [x[1] / (x[2] + 1) for x in rows]
        def sp(f, y):
            return spearman([f(x) for x in rows], y)
        out.append(dict(date=date, time=tm, n=len(rows),
                        v0=sp(lambda x: x[3], v), v0_perday=sp(lambda x: x[3], vd),
                        bid=sp(lambda x: float(x[0]['bid']), v),
                        monthly=spearman_known([x[0]['monthly_posts'] for x in rows], v),
                        total=sp(lambda x: float(x[0]['total']), v),
                        golden=spearman_known([x[0]['golden'] for x in rows], v)))
    import csv as _csv
    path = ROOT / 'index/calibration_log.csv'
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = _csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    print('스냅샷별 순위상관(n>=5). v0=기회점수, *_perday=경과일 보정(조회수/(경과일+1))')
    print(f"{'스냅샷':<18}{'n':>3}{'v0':>6}{'v0/일':>7}{'입찰가':>7}{'월발행':>7}{'검색량':>7}")
    for o in out:
        print(f"{o['date']+' '+o['time']:<18}{o['n']:>3}{o['v0']:>6}{o['v0_perday']:>7}{o['bid']:>7}{o['monthly']:>7}{o['total']:>7}")
    print('저장: index/calibration_log.csv (표본 20편 전에는 방향만 본다)')


if __name__ == '__main__':
    main()
