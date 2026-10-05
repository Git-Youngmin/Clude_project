#!/usr/bin/env python3
"""이미 쓴 글을 키워드로 찾는다. index/ARTICLES.md 전체를 읽지 않고 필요한 글만 확인하기 위한 도구.
사용:
  python scripts/find_articles.py 키워드1 키워드2 ...   제목·파일명·분류·시리즈에 키워드가 하나라도 들어간 글
  python scripts/find_articles.py --recent 5            최근 작성 글 5편(도입 문구·FAQ 개수 포함, 변주 확인용)
  python scripts/find_articles.py --categories          분류별 글 수
- 중복 주제 확인과 "앞서 정리한 글" 내부 링크 확인에 쓴다. 여기 없는 글은 존재하지 않는 글이다
- 띄어쓰기는 무시하고 비교한다 (예: '건강 검진' = '건강검진')
- 실제 블로그에 올라간 것은 발행본이다. 발행 제목(index/published.csv)도 함께 검색하고, 다르면 발행 제목을 보여준다
"""
import argparse, collections, csv, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import file_key

CSV = pathlib.Path(__file__).resolve().parent.parent / 'index' / 'articles.csv'
PUB = CSV.parent / 'published.csv'


def norm(s):
    return ''.join((s or '').split()).lower()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('keywords', nargs='*')
    ap.add_argument('--recent', type=int, help='최근 작성 글 N편')
    ap.add_argument('--categories', action='store_true', help='분류별 글 수')
    ap.add_argument('--all', action='store_true', help='대체된(superseded) 파일도 포함')
    a = ap.parse_args()
    with CSV.open(encoding='utf-8-sig') as f:
        rows = sorted(csv.DictReader(f), key=lambda r: int(r['seq']))
    pub = {}
    if PUB.exists():
        with PUB.open(encoding='utf-8-sig') as f:
            pub = {r['url']: r['title'] for r in csv.DictReader(f)}
    for r in rows:
        r['pub_title'] = pub.get(r.get('published_url', ''), '')
    if not a.all:
        rows = [r for r in rows if r['status'] != 'superseded' or r['pub_title']]
    shown = lambda r: r['pub_title'] or r['title']

    if a.categories:
        c = collections.Counter(r['category'] or '미분류' for r in rows)
        print(f'전체 {len(rows)}편: ' + ', '.join(f'{k} {v}' for k, v in c.most_common()))
    if a.recent:
        print(f'최근 {a.recent}편 (seq | FAQ | 도입 첫 줄 | 제목)')
        for r in rows[-a.recent:]:
            print(f"{r['seq']} | FAQ {r['faq']} | {r['opener'][:30]} | {shown(r)}")
    if a.keywords:
        keys = [norm(k) for k in a.keywords]
        hits = [r for r in rows
                if any(k in norm(' '.join([r['title'], r['pub_title'], file_key(r['file']), r['category'], r['series']])) for k in keys)]
        print(f"'{' '.join(a.keywords)}' 관련 글 {len(hits)}편" + ('' if hits else ' (없음: 이 주제로 쓴 글이 없다)'))
        for r in hits:
            st = r['status'] + (' ' + r['published_url'].rsplit('/', 1)[-1] if r.get('published_url') else '')
            print(f"{r['seq']} | {shown(r)} | {file_key(r['file'])} | {r['category']}{' / ' + r['series'] if r['series'] else ''} | {st}")
    if not (a.keywords or a.recent or a.categories):
        ap.print_help()


if __name__ == '__main__':
    main()
