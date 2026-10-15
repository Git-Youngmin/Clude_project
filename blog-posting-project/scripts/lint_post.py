#!/usr/bin/env python3
"""네이버 블로그 글 자동 검수.
규칙 출처: docs/NAVER_OVERRIDES.md, docs/SOURCE_POLICY.md, docs/SEO_GUIDELINE_ORIGINAL.md

사용:
  python scripts/lint_post.py posts/xxx_naver.txt [...]  [--time-sensitive] [--no-refs] [--check-variety] [--summary]
종료 코드: ERROR가 하나라도 있으면 1.
"""
import argparse, csv, json, pathlib, re, sys
from urllib.parse import urlparse
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *  # noqa

ROOT = pathlib.Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'scripts' / 'source_domains.json').read_text(encoding='utf-8'))

AI_PHRASES = ["매우 중요합니다", "필수적입니다", "다양한 장점이 있습니다", "효과적으로 활용할 수 있습니다",
              "성공적인 결과를 얻을 수 있습니다", "이를 통해 많은 도움을 받을 수 있습니다",
              "오늘날 빠르게 변화하는 시대에", "현대 사회에서", "결론적으로 말씀드리면"]
FAB_PHRASES = ["직접 써봤", "직접 사용해", "직접 구매", "구매해봤", "직접 방문", "방문해봤", "직접 테스트",
               "몇 달 사용", "몇 주 사용", "실제 고객이 말"]
STAT_PHRASES = ["사용자 90%", "대부분의 전문가가 추천", "검색량이 3배", "전환율이"]
BAD_H2 = re.compile(r'^▶\s*(도입|본문|정리|마무리|결론|한눈에 보는 요약)\s*$', re.M)
PLACEHOLDER = re.compile(r'\[여기|TODO|OOO|○○○|XXX|링크 붙여넣기')
DATE_STAMP = re.compile(r'20\d\d년\s*\d{1,2}월\s*기준')
TIME_WORDS = re.compile(r'정책|제도|가격|비용|보험|급여|규제|인상|시행|지원금|환급|요금|세금|공제|개편')
DISCLAIMER = re.compile(r'대신하지 않|권유하지 않|추천하지 않|보증하지 않|확인하시기 바랍니다|상담하시길|진료를 받으시|진단을 받으시')
XREF = re.compile(r'앞서[^.\n]{0,40}?(글|편)')
ASCII_NAME = re.compile(r'^[a-z0-9_]+_naver\.txt$')


def classify(url):
    host = (urlparse(url).hostname or '').lower().removeprefix('www.')

    def match(domains):
        return any(host == d or host.endswith('.' + d) for d in domains)
    if match(CFG['block']):
        return 'block', host
    if match(CFG['caution']):
        return 'caution', host
    if match(CFG['ab']):
        return 'ab', host
    return 'unknown', host


def load_index(path):
    p = pathlib.Path(path)
    if not p.exists():
        return []
    with p.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    rows.sort(key=lambda r: int(r.get('seq') or 0))
    return rows


# FAQ가 본문에서 이미 답한 내용을 되풀이하는지 점검한다(규칙: NAVER_OVERRIDES §4-16). 사람이 판단하는 WARN 용이다.
# 기준 값은 최근 9편 FAQ 31개를 사람이 '새 내용/일부 겹침/많이 겹침'으로 나눈 것에 맞춰 잡았다(docs/ANALYSIS_LOG.md 2026-10-15).
FAQ_STOP = set('있나요 하나요 되나요 어떻게 무엇 어느 경우 때문 그리고 하지만 또는 한다 합니다 있습니다 입니다 됩니다 같은 이런 그런 이미 따로 정리 다만 수도 수는 것을 것은 것이 하는 되는 있는 있고 대한 통해 관련 여부 확인'.split())
FAQ_JOSA = re.compile(r'(으로|에서|에게|까지|부터|입니다|합니다|됩니다|있습니다|습니다|인가요|하나요|되나요|나요|세요|하고|하며|해서|이며|이고|으며|에는|에도|이나|거나|은|는|이|가|을|를|의|에|로|과|와|도|만)$')
FAQ_PARA_WARN = 0.35    # 답변 핵심어 중 본문 한 문단에 들어 있는 비율
FAQ_HEAD_WARN = 0.60    # 질문 핵심어 중 본문 소제목 하나에 들어 있는 비율


def _toks(s):
    s = re.sub(r'[^\w가-힣]', ' ', s)
    out = []
    for w in s.split():
        w = FAQ_JOSA.sub('', w)
        if len(w) >= 2 and w not in FAQ_STOP:
            out.append(w)
    return out


def faq_overlap(d):
    """FAQ 질문·답변이 본문과 겹치는 항목을 [(번호, 질문, 이유)]로 돌려준다."""
    if not d['faq']:
        return []
    body_secs = [s for s in d['sections'] if s is not d['faq'] and s is not d['refs'] and s is not d['related']]
    heads = [s['heading'] for s in body_secs]
    heads += [ln[2:].strip() for ln in d['body'].split('\n') if ln.startswith('▷ ')]
    intro = d['body'].split('\n▶')[0]
    full = '\n'.join([intro] + ['\n'.join(s['lines']) for s in body_secs])
    paras = [p for p in re.split(r'\n\s*\n', full) if len(p.strip()) > 30]
    faq = '\n'.join(d['faq']['lines']).strip() + '\n'
    out = []
    for i, (q, a) in enumerate(re.findall(r'Q\.\s*(.+?)\nA\.\s*(.+?)(?=\nQ\.|\Z)', faq, re.S), 1):
        qt, at = set(_toks(q)), set(_toks(a))
        hq = max((len(qt & set(_toks(h))) / max(1, len(qt)) for h in heads), default=0)
        pc = max((len(at & set(_toks(p))) / max(1, len(at)) for p in paras), default=0)
        why = []
        if hq >= FAQ_HEAD_WARN:
            why.append(f'질문이 본문 소제목과 {hq:.0%} 겹침')
        if pc >= FAQ_PARA_WARN:
            why.append(f'답변 핵심어의 {pc:.0%}가 본문 한 문단에 이미 있음')
        if why:
            out.append((i, q.strip(), ', '.join(why)))
    return out


def lint(path, a, index_rows):
    res = []
    p = pathlib.Path(path)
    text = p.read_text(encoding='utf-8')
    d = parse(text)
    E = lambda m: res.append(('ERROR', m))
    W = lambda m: res.append(('WARN', m))
    I = lambda m: res.append(('INFO', m))

    if not ASCII_NAME.match(p.name):
        W('파일명이 영문 소문자_숫자_밑줄 + _naver.txt 규칙이 아님 (한글 파일명은 표시가 깨질 수 있음)')
    if not d['has_markers']:
        E('[제목 후보] / [제목] / [태그] 마커 중 누락이 있음')
        return res
    if len(d['candidates']) != 5:
        E(f"제목 후보가 5개가 아님 ({len(d['candidates'])}개)")
    if not d['title']:
        E('[제목] 아래 최종 제목이 비어 있음')
    if len(d['tags']) < 5:
        W(f"태그가 5개 미만 ({len(d['tags'])}개)")

    body = d['body']
    if PLACEHOLDER.search(body):
        E('자리표시자 문구가 남아 있음 (예: [여기에 ...], TODO, OOO)')
    if BAD_H2.search(body):
        E("형식용 H2 사용 금지: 도입/본문/정리/마무리/결론/한눈에 보는 요약 (원문 §6, §24)")
    if re.search(r'^#{1,4}\s', body, re.M) or '**' in body:
        E('마크다운(#, **)이 섞여 있음. 네이버 블로그는 ▶ / ▷ 기호만 사용')

    # 구조
    cs = content_sections(d)
    n = len(cs)
    if n < 3:
        E(f'본문 H2(▶)가 3개 미만 ({n}개)')
    elif n > 5:
        W(f'본문 H2(▶)가 5개 초과 ({n}개). 가능하면 3~5개')
    no_h3 = [s['heading'] for s in cs if h3_in(s) == 0]
    if no_h3:
        W(f'H3(▷)가 없는 H2: {len(no_h3)}개 (원문 §7은 모든 H2 아래 H3 최소 1개)')

    # FAQ
    if not d['faq']:
        E("'▶ 자주 묻는 질문' 섹션 없음")
    else:
        q, ans = faq_counts(d)
        if q != ans:
            E(f'FAQ의 Q({q})와 A({ans}) 개수가 다름')
        if not 2 <= q <= 4:
            E(f'FAQ 개수가 2~4개 범위를 벗어남 ({q}개)')
        for i, qq, why in faq_overlap(d):
            W(f"FAQ {i}번 '{qq[:30]}'이 본문과 겹칠 수 있음({why}). 본문에 없는 예외·후속 행동으로 바꾸거나 의도라면 보고에 이유를 적는다(NAVER_OVERRIDES §4-16)")

    # 참고 자료
    urls = ref_urls(d)
    if not a.no_refs:
        if not d['refs']:
            E("'▶ 참고 자료' 섹션 없음 (개인 경험 글만 --no-refs 허용)")
        elif len(urls) < 2:
            E(f'참고 링크가 2개 미만 ({len(urls)}개)')
    kinds = [classify(u) for u in urls]
    for k, h in kinds:
        if k == 'block':
            E(f'사용 금지 출처 도메인: {h}')
        elif k == 'caution':
            W(f'주의 출처 도메인({h}): 단독 근거로 쓰지 말고 본문에 출처를 밝혔는지 확인')
        elif k == 'unknown':
            I(f'미분류 도메인({h}): 신뢰도 점검 후 scripts/source_domains.json에 등록')
    if urls and not any(k == 'ab' for k, _ in kinds):
        W('공식기관·언론 등 A/B급 출처가 하나도 없음')

    # 함께 보면 좋은 글: 실제 발행된 내 글 주소만 허용
    rel = related_urls(d)
    if d['related']:
        pub_csv = ROOT / 'index' / 'published.csv'
        known = set()
        if pub_csv.exists():
            with pub_csv.open(encoding='utf-8-sig') as f:
                known = {r['url'] for r in csv.DictReader(f)}
        bad = [u for u in rel if u.split('?')[0] not in known]
        if bad:
            E(f'함께 보면 좋은 글에 발행 목록(index/published.csv)에 없는 주소: {bad[0]} 등 {len(bad)}개. '
              f'scripts/related_links.py로 만든다')
        if not 1 <= len(rel) <= 5:
            W(f'함께 보면 좋은 글 링크가 {len(rel)}개 (1~5개 권장)')

    # 날짜 스탬프
    head = body[:900]
    time_sensitive = a.time_sensitive or bool(TIME_WORDS.search(d['title']))
    if not DATE_STAMP.search(body):
        (E if a.time_sensitive else W)("'20XX년 X월 기준' 날짜 표기가 없음")
    elif time_sensitive and not DATE_STAMP.search(head):
        W('시점 의존 주제인데 결론/첫 문단에 날짜 표기가 없음 (맨 아래 면책문에만 있는지 확인)')

    # 면책
    tail = body[max(0, len(body) - 1800):]
    if not DISCLAIMER.search(tail):
        W('끝부분에 면책·확인 안내 문구가 없음 (의료·금융 YMYL)')

    # 문체·금지 표현
    for ph in AI_PHRASES:
        if ph in body:
            W(f"AI 문체 표현: '{ph}' (원문 §23)")
    for ph in FAB_PHRASES:
        if ph in body:
            W(f"경험 창작 의심 표현: '{ph}' (사용자가 제공한 경험이 아니면 삭제, 원문 §14)")
    for ph in STAT_PHRASES:
        if ph in body:
            W(f"출처 없는 통계 의심 표현: '{ph}' (원문 §15)")

    # 분량
    c = char_count(d)
    if c < 1200:
        W(f'분량이 짧음 (공백 제외 {c}자). 검색 의도를 충분히 해결했는지 확인')

    # 내부 참조(수동 확인용)
    refs = sorted({m.group(0) for m in XREF.finditer(body)})
    for r in refs:
        I(f"내부 참조 확인 필요(scripts/find_articles.py로 실제 있는 글인지): '{r}'")

    # 변주 검사 (새 글 작성 시 --check-variety)
    if a.check_variety and index_rows:
        me = file_key(p.name)
        recent = [r for r in index_rows if file_key(r.get('file', '')) != me][-5:]
        op = first_line(d)
        same = sum(1 for r in recent if r.get('opener') == op)
        if same >= 2:
            W(f"도입 문구가 최근 5편 중 {same}편과 동일: '{op}' (원문 §10 기계적 구조 회피)")
        last3 = [int(r.get('faq') or 0) for r in index_rows if file_key(r.get('file', '')) != me][-3:]
        q, _ = faq_counts(d)
        if len(last3) == 3 and all(x == q for x in last3):
            W(f'FAQ 개수가 최근 3편과 모두 {q}개로 동일 (주제 복잡도에 맞게 2~4개로 변주)')
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='+')
    ap.add_argument('--time-sensitive', action='store_true', help='정책·가격·규제 등 시점 의존 주제. 날짜 표기 누락을 ERROR로')
    ap.add_argument('--no-refs', action='store_true', help='개인 경험 글처럼 참고 링크가 없는 글')
    ap.add_argument('--check-variety', action='store_true', help='index/articles.csv와 비교해 도입 문구·FAQ 개수 반복 검사')
    ap.add_argument('--index', default=str(ROOT / 'index' / 'articles.csv'))
    ap.add_argument('--summary', action='store_true', help='여러 파일이면 마지막에 합계 출력')
    ap.add_argument('--quiet', action='store_true', help='파일별 상세 대신 합계만')
    a = ap.parse_args()
    idx = load_index(a.index) if a.check_variety else []
    tot = {'ERROR': 0, 'WARN': 0, 'INFO': 0}
    files_with_error = 0
    for path in a.paths:
        res = lint(path, a, idx)
        for lv, _ in res:
            tot[lv] += 1
        if any(lv == 'ERROR' for lv, _ in res):
            files_with_error += 1
        if not a.quiet:
            print(f'\n== {path}')
            if not res:
                print('  OK')
            for lv, m in res:
                print(f'  {lv}: {m}')
    if a.summary or a.quiet or len(a.paths) > 1:
        print(f"\n[합계] 파일 {len(a.paths)}개 · ERROR {tot['ERROR']} (오류 있는 파일 {files_with_error}) · WARN {tot['WARN']} · INFO {tot['INFO']}")
    sys.exit(1 if tot['ERROR'] else 0)


if __name__ == '__main__':
    main()
