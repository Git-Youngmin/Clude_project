#!/usr/bin/env python3
"""심평원 비급여 진료비용 정보(공공데이터포털 OpenAPI) 조회: 항목 검색, 종별·시도 통계, 병원급 기관 수, 활용 판정.

범위: 이 API는 **병원급 이상**(상급종합·종합병원·병원·요양병원·치과병원·한방병원)만 준다. 의원·치과의원·한의원 자료는 없다(2026-10-09 확정).
방침(사용자 지시 2026-10-09): 병원급 이상으로 충분한 항목은 API를 쓰고(범위를 밝힌다), 아닌 항목은 사용자에게 심평원 화면 캡처를 요청한다.

사용:
  python scripts/hira_npay.py 인레이 레진              항목 검색(코드·이름·판정)
  python scripts/hira_npay.py --item 2Z9610001         종별·시도 통계와 판정을 줄글 목록으로 출력(블로그에 표 금지라 목록)
  python scripts/hira_npay.py --item 라식 --save       reference/hira_npay_api_<코드>_<날짜>.md에도 저장
  python scripts/hira_npay.py --item MRI --no-count    병원급 기관 수 조회(호출 3회)를 건너뜀
캐시: reference/hira_npay_api_cache_<날짜>/ (codes·clcd·sido csv, hosp_n.csv). 데이터가 월 1회 갱신이라 같은 달이면 호출 없이 재사용하고,
      달이 바뀌면 새로 받는다(약 9회). 모든 호출은 datagokr_api.py를 거쳐 일일 상한·간격·일별 합계(index/api_usage.csv)를 지킨다.
출처 표기(글): "건강보험심사평가원 비급여 진료비용 정보(공공데이터포털 OpenAPI), 병원급 이상 기준, 조회일". 병원 이름·URL은 글에 쓰지 않는다.
"""
import argparse, csv, datetime, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import datagokr_api as api

ROOT = HERE.parent
REF = ROOT / 'reference'
SVC = 'nonPaymentDamtInfoService'
KST = datetime.timezone(datetime.timedelta(hours=9))
CLS = [('All', '병원급 이상 전체'), ('Usgh', '상급종합'), ('Gnhp', '종합병원'), ('Hosp', '병원')]
# 시도 열 이름은 문서가 아니라 실제 응답 기준(2026-10-09 확인). 광주 열은 없고 전남에 합쳐진 것으로 보인다(웹 화면의 '전남광주'와 같은 방식, 추정)
SIDO = [('Sl', '서울'), ('Ps', '부산'), ('Ich', '인천'), ('Tg', '대구'), ('Dj', '대전'), ('Usn', '울산'), ('Kyg', '경기'), ('Kaw', '강원'),
        ('Ccb', '충북'), ('Ccn', '충남'), ('Clb', '전북'), ('Cln', '전남·광주(추정)'), ('Ksb', '경북'), ('Ksn', '경남'), ('Chj', '제주'), ('Sj', '세종')]

# 활용 판정(추정). 의원 비중은 API로 알 수 없어 항목 성격으로 나눈다. 틀리면 이 목록을 고친다.
HOSPITAL_HEAVY = ('MRI', '초음파', '처치 및 수술료', '보조생식술', '인체조직', '치료재료', '병리검사', '내시경')
CLINIC_HEAVY = ('시력교정술', '모발이식', '치과', '이학요법', '한방', '미용')


def verdict(mdiv, name):
    s = f'{mdiv} {name}'
    if any(k in s for k in CLINIC_HEAVY):
        return '캡처 요청', '의원 비중이 클 것으로 추정되는 항목(시력교정·모발이식·치과·도수치료·한방·미용). 사용자에게 심평원 화면 캡처를 요청한다'
    if any(k in s for k in HOSPITAL_HEAVY):
        return '활용', '병원급 중심 항목으로 추정. "병원급 이상 기준"이라고 범위를 밝히고 쓴다'
    return '확인 필요', '의원 비중을 판단하기 어렵다. API 병원급 값을 보여주고 사용자에게 캡처가 필요한지 묻는다'


def cache_dir(refresh=False):
    month = datetime.datetime.now(KST).strftime('%Y-%m')
    dirs = sorted(REF.glob('hira_npay_api_cache_*'))
    if dirs and dirs[-1].name.split('_')[-1][:7] == month and not refresh and (dirs[-1] / 'clcd.csv').exists():
        return dirs[-1]
    d = REF / f"hira_npay_api_cache_{datetime.datetime.now(KST).strftime('%Y-%m-%d')}"
    d.mkdir(exist_ok=True)
    print(f'새 달 데이터 받는 중({d.name}): 호출 약 9회(코드 1페이지 이상 + 종별 + 시도 각 3페이지)', file=sys.stderr)
    for name, op, n in (('codes', 'getNonPaymentItemCodeList2', 1000), ('clcd', 'getNonPaymentItemClcdList', 300),
                        ('sido', 'getNonPaymentItemSidoCdList', 300)):
        rows, pg = [], 1
        while True:
            r = api.get(SVC, op, pageNo=pg, numOfRows=n)['response']['body']
            it = (r.get('items') or {}).get('item', []) if r.get('items') else []
            rows += it if isinstance(it, list) else [it]
            if len(rows) >= r['totalCount'] or not it:
                break
            pg += 1
        keys = []
        for r in rows:           # 항목마다 키가 달라서(값이 없으면 생략) 합집합으로 열을 만든다
            keys += [k for k in r if k not in keys]
        with (d / f'{name}.csv').open('w', newline='', encoding='utf-8-sig') as f:
            w = csv.DictWriter(f, fieldnames=keys, extrasaction='ignore')
            w.writeheader()
            w.writerows(rows)
    return d


def read(d, name):
    return list(csv.DictReader((d / f'{name}.csv').open(encoding='utf-8-sig')))


def find(d, query):
    toks = query.replace(' ', '').lower()
    out = []
    for c in read(d, 'codes'):
        if all(t in c['npayKorNm'].replace(' ', '').lower() for t in query.lower().split()) or toks in c['npayKorNm'].replace(' ', '').lower():
            out.append(c)
    return out


def hosp_counts(d, code):
    f = d / 'hosp_n.csv'
    rows = list(csv.DictReader(f.open(encoding='utf-8-sig'))) if f.exists() else []
    for r in rows:
        if r['npayCd'] == code:
            return r
    r = {'npayCd': code}
    for cl, key in (('01', 'usgh'), ('11', 'gnhp'), ('21', 'hosp')):
        b = api.get(SVC, 'getNonPaymentItemHospList2', pageNo=1, numOfRows=1, itemCd=code, clCd=cl)['response']['body']
        r[key] = str(b.get('totalCount', 0))
    rows.append(r)
    with f.open('w', newline='', encoding='utf-8-sig') as fh:
        w = csv.DictWriter(fh, fieldnames=['npayCd', 'usgh', 'gnhp', 'hosp'])
        w.writeheader()
        w.writerows(rows)
    return r


def won(x):
    try:
        v = int(float(x))
    except (TypeError, ValueError):
        return '자료 없음'
    return f'{v:,}원' if v else '자료 없음'


def report(d, code, count=True):
    cm = {c['npayCd']: c for c in read(d, 'codes')}
    cl = {c['npayCd']: c for c in read(d, 'clcd')}
    sd = {c['npayCd']: c for c in read(d, 'sido')}
    if code not in cl:
        return f'{code}: 종별 통계가 없는 항목입니다(코드 목록에는 {"있음" if code in cm else "없음"}). 사용자에게 캡처를 요청하세요'
    c, s, name = cl[code], sd.get(code), cl[code]['npayKorNm']
    mdiv = cm.get(code, {}).get('npayMdivCdNm', '')
    v, why = verdict(mdiv, name)
    L = [f'# {name} ({code}) 심평원 비급여 API, 병원급 이상 기준, 자료 기준일 {c["stdDate"]}, 캐시 {d.name}',
         f'- 판정(추정): **{v}** · {why}',
         '', '## 종별(원)']
    for k, label in CLS:
        L.append(f"- {label}: 평균 {won(c['prcAvg' + k])} / 중간 {won(c['middAvg' + k])} / 최소 {won(c['prcMin' + k])} / 최대 {won(c['prcMax' + k])}")
    if s:
        L += ['', '## 시도별 평균(원, 병원급 이상 기준, 자료 없음은 해당 시도에 보고 기관 없음)']
        L.append('- ' + ' / '.join(f"{lab} {won(s.get('prcAvg' + k))}" for k, lab in SIDO))
    if count:
        h = hosp_counts(d, code)
        n = int(h['usgh']) + int(h['gnhp']) + int(h['hosp'])
        L += ['', '## 병원급 기관 수(상급종합·종합병원·병원)',
              f"- 상급종합 {h['usgh']}곳 / 종합병원 {h['gnhp']}곳 / 병원 {h['hosp']}곳 (합계 {n}곳). 요양병원·치과병원·한방병원은 제외한 수"]
    L += ['', '## 쓸 때 주의', '- 의원·치과의원·한의원 가격은 포함되지 않는다. 심평원 웹 화면(의원 포함) 수치와 한 문장에 섞지 않는다',
          '- 출처: 건강보험심사평가원 비급여 진료비용 정보(공공데이터포털 OpenAPI), 병원급 이상 기준, 조회일. 병원 이름·URL은 쓰지 않는다']
    return '\n'.join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('query', nargs='*')
    ap.add_argument('--item')
    ap.add_argument('--save', action='store_true')
    ap.add_argument('--no-count', action='store_true')
    ap.add_argument('--refresh', action='store_true')
    a = ap.parse_args()
    d = cache_dir(a.refresh)
    if a.item:
        m = [c for c in read(d, 'codes') if c['npayCd'] == a.item] or find(d, a.item)
        if len(m) != 1:
            sys.exit(f'"{a.item}" 일치 {len(m)}건. 먼저 항목 검색으로 코드를 확인하세요: python scripts/hira_npay.py {a.item}')
        text = report(d, m[0]['npayCd'], not a.no_count)
        print(text)
        if a.save:
            out = REF / f"hira_npay_api_{m[0]['npayCd']}_{datetime.datetime.now(KST).strftime('%Y-%m-%d')}.md"
            out.write_text(text + '\n', encoding='utf-8')
            print(f'\n저장: {out.relative_to(ROOT)}', file=sys.stderr)
    elif a.query:
        ms = find(d, ' '.join(a.query))
        print(f'"{" ".join(a.query)}" 항목 {len(ms)}건 (캐시 {d.name})')
        for c in ms[:25]:
            v, _ = verdict(c['npayMdivCdNm'], c['npayKorNm'])
            print(f"  {c['npayCd']:<12} [{v}] {c['npayKorNm'][:70]}")
        if len(ms) > 25:
            print(f'  … {len(ms) - 25}건 더. 검색어를 더 구체적으로')
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
