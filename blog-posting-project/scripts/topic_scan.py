#!/usr/bin/env python3
"""탐색 트랙 발굴 스캔: 이슈형 시드 질의로 최근 7일 뉴스 제목을 모아 새 의학·제도 주제 후보를 눈으로 고른다.

점수(기회점수)는 이미 정한 후보의 순서만 매기므로, 새로 뜨는 주제는 이 스캔(+ questions.py 독자 질문)으로 먼저 찾는다.
고른 후보는 `keyword_research.py`로 수치를 조회하고 BACKLOG의 '탐색' 표시로 올린다.

사용:
  python scripts/topic_scan.py                 기본 시드 전체(제목 최대 12개씩)
  python scripts/topic_scan.py "시드1" "시드2" 지정한 시드만
  python scripts/topic_scan.py --days 3 --n 8  최근 3일, 시드당 8개
출력: 시드별 최근 기사 제목(중복 제거). 기사 본문·링크는 쓰지 않는다(근거는 쓰기 전에 공식 자료로 따로 확인).
2027-01-25 16:00(KST)부터 최신순이 없어 정확도순 상위 200개 중 최근 기사만 고른다(시드당 최대 10회 호출). 새 소식이 빠질 수 있다.
"""
import argparse, datetime, html, re, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api

SEEDS = ['식약처 허가 신약', '건강보험 적용 확대', '급여 기준 개정 시행', '비급여 급여화', '감염병 유행 증가',
         '실손보험 개편', '건강검진 변경', '예방접종 지원 확대', '희귀질환 치료제 급여', '의료비 지원 대상 확대',
         '건강기능식품 식약처', '의약품 안전성 서한 부작용', '보건복지부 시행 의료']


def clean(t):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', t))).strip()


def scan(seed, days, n, seen):
    latest = naver_api.hub_spec()['date_sort']
    res = naver_api.hub_search('/search/v1/news', seed, 'date' if latest else 'sim', 100 if latest else 200)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    out = []
    for it in res.get('items', []):
        try:
            d = datetime.datetime.strptime(it['pubDate'][:16], '%a, %d %b %Y').date()
        except (KeyError, ValueError):
            continue
        if (today - d).days >= days:
            continue
        t = clean(it.get('title', ''))
        key = re.sub(r'\W', '', t)[:20]
        if not t or key in seen:
            continue
        seen.add(key)
        out.append((d, t))
        if len(out) >= n:
            break
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('seeds', nargs='*')
    ap.add_argument('--days', type=int, default=7)
    ap.add_argument('--n', type=int, default=12)
    a = ap.parse_args()
    seen = set()
    for s in (a.seeds or SEEDS):
        items = scan(s, a.days, a.n, seen)
        print(f"\n## {s} ({len(items)}건, 최근 {a.days}일)")
        for d, t in items:
            print(f"  {d:%m-%d} {t[:70]}")


if __name__ == '__main__':
    main()
