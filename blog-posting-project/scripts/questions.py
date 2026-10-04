#!/usr/bin/env python3
"""독자 질문 모으기: 지식iN·카페 최신 글 제목에서 실제 질문을 뽑아 FAQ·소제목 후보로 쓴다.

사용:
  python scripts/questions.py "키워드" ["키워드2" ...] [--n 20]   (띄어쓴 키워드는 따옴표로 묶는다)

- 지식iN·카페 검색 API를 최신순으로 부른다(정확도순은 홍보용으로 심어 둔 질문이 섞여 쓰지 않는다, 2026-10-04 확인)
- 제목이나 요약에 키워드의 모든 단어가 들어간 것만, 중복 없이, 키워드당 최대 --n개(기본 20)를 한 줄씩 출력한다
- 쓰는 법: 독자가 실제로 묻는 **주제**를 고르는 데만 쓴다. 질문 문장을 그대로 베끼지 않고, 답변 내용은 근거로 쓰지 않는다
  (C급 출처, SOURCE_POLICY.md). 답은 공식 출처로 확인한다
- 호출 수: 키워드당 2회(지식iN 1 + 카페 1)
"""
import argparse, html, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api

SOURCES = [('kin', '/search/v1/kin', '지식iN'), ('cafe', '/search/v1/cafearticle', '카페')]


def clean(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s or ''))).strip()


def norm(s):
    return re.sub(r'[^0-9A-Za-z가-힣]', '', s)


def collect(keyword, n):
    words = [w for w in keyword.split() if len(w) >= 2] or [keyword]
    seen, out = set(), []
    for tag, uri, label in SOURCES:
        res = naver_api.hub_request('GET', uri, query={'query': keyword, 'display': 100, 'start': 1, 'sort': 'date'})
        for it in res.get('items', []):
            title, desc = clean(it.get('title')), clean(it.get('description'))
            if not all(norm(w) in norm(title + desc) for w in words):
                continue
            key = norm(title)
            if len(key) < 6 or key in seen:
                continue
            seen.add(key)
            out.append((label, title[:70]))
    # 질문형(?, 나요, 까요, 되나, 언제, 얼마 등)을 앞에, 나머지는 뒤에 둔다
    q = re.compile(r'\?|나요|까요|되나|될까|언제|얼마|어떻게|왜|괜찮')
    ranked = sorted(out, key=lambda x: not q.search(x[1]))
    return ranked[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='+')
    ap.add_argument('--n', type=int, default=20)
    a = ap.parse_args()
    for k in a.keywords:
        rows = collect(k, a.n)
        print(f'[{k}] 최근 질문 {len(rows)}개 (지식iN·카페 최신순, 주제 참고용)')
        for label, t in rows:
            print(f'- {t} ({label})')


if __name__ == '__main__':
    main()
