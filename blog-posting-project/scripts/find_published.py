#!/usr/bin/env python3
"""발행 주소 자동 찾기: 장부(index/published.csv)에 아직 없는 최근 글을 네이버 공식 블로그 검색 API로 찾아 등록한다.

사용:
  python scripts/find_published.py                 최근 14일 안에 저장소에 추가됐고 장부에 없는 글을 찾아 등록
  python scripts/find_published.py --dry-run       찾기만 하고 등록하지 않음
  python scripts/find_published.py --days 30       범위를 넓힘
  python scripts/find_published.py --file posts/x_naver.txt [--dry-run]   특정 글만(이미 등록된 글이면 확인용)

방법: 글 파일의 [제목]을 블로그 검색 API(sort=sim)에 넣고, 결과 최대 1,000개 안에서 내 블로그 글을 찾는다.
- 제목이 같으면(API가 50자 안팎에서 자르므로 앞부분이 같으면) 등록한다(match 열 'api'). 제목이 달라진 글은 유사 후보로만 알리고 등록하지 않는다
  (발행 때 제목을 바꾼 글이 있어서 사용자가 확인한 뒤 sync_published.py --add로 등록한다)
- 날짜는 API가 일 단위로만 준다(time 열은 비움). 정확한 발행 시각은 RSS 붙여넣기(ROUTINES.md R5)로 보정한다
- 못 찾으면 '색인 대기'다. 누락이라고 단정하지 않는다(index_check.py 설명과 같다). 보통 발행 하루 안에 잡힌다
- 제목이 흔해 결과가 1,000개를 넘고 못 찾으면 '판단 불가'다
- 네이버 블로그·RSS 페이지에는 접속하지 않는다(robots.txt). 공식 검색 API만 쓴다. 호출: 글 1편에 최대 10회
등록 뒤에는 python scripts/build_index.py 를 실행한다.
"""
import argparse, csv, datetime, difflib, html, io, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import naver_api

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / 'index' / 'published.csv'
BLOG = 'blog.naver.com/hym980610/'


def read_pub():
    with PUB.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def post_title(path):
    lines = path.read_text(encoding='utf-8').split('\n')
    for i, ln in enumerate(lines):
        if ln.strip() == '[제목]':
            for nxt in lines[i + 1:]:
                if nxt.strip():
                    return nxt.strip()
    return ''


def norm(t):
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    return re.sub(r'[\s\W_]+', '', t).lower()


def added_days_ago(path):
    """저장소에 처음 추가된 뒤 며칠 지났는지(커밋 기록). 커밋이 없으면 파일 수정 시각 기준."""
    out = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%at', '--', str(path)],
                         cwd=ROOT, capture_output=True, text=True).stdout.split()
    ts = int(out[-1]) if out else int(path.stat().st_mtime)
    return (datetime.datetime.now().timestamp() - ts) / 86400


def search_blog(title):
    """제목으로 블로그 검색 API를 훑어 내 블로그 글 목록과 전체 결과 수를 돌려준다."""
    mine, total, start = [], 0, 1
    while start <= 1000:
        res = naver_api.hub_request('GET', '/search/v1/blog', query={'query': title, 'display': 100,
                                                                      'start': start, 'sort': 'sim'})
        total = res.get('total', 0)
        items = res.get('items', [])
        for i, it in enumerate(items, start):
            if BLOG in it.get('link', ''):
                mine.append((i, it))
        if not items or start + 100 > min(total, 1000):
            break
        start += 100
    return mine, total


def append_rows(rows):
    raw = PUB.read_bytes()
    text = raw.decode('utf-8-sig')
    nl = '\r\n' if '\r\n' in text else '\n'
    if not text.endswith(nl):
        text += nl
    buf = io.StringIO(newline='')
    w = csv.writer(buf, lineterminator=nl)
    for r in rows:
        w.writerow([r['log_no'], r['url'], r['title'], r['date'], '', r['file'], 'api'])
    bom = '﻿' if raw.startswith(b'\xef\xbb\xbf') else ''
    PUB.write_bytes((bom + text + buf.getvalue()).encode('utf-8'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--days', type=float, default=14)
    ap.add_argument('--file', action='append')
    a = ap.parse_args()

    pub = read_pub()
    done_files = {r['file'] for r in pub}
    done_nos = {r['log_no'] for r in pub}
    if a.file:
        cands = [pathlib.Path(f) if pathlib.Path(f).is_absolute() else ROOT / f for f in a.file]
    else:
        cands = [p for p in sorted((ROOT / 'posts').glob('*_naver.txt'))
                 if p.name not in done_files and added_days_ago(p) <= a.days]
    if not cands:
        print(f'장부에 없는 최근 글이 없다(범위 {a.days:g}일).')
        return
    found = []
    for p in cands:
        title = post_title(p)
        if not title:
            print(f'- {p.name}: [제목]을 읽지 못함'); continue
        mine, total = search_blog(title)
        ft = norm(title)
        # API는 제목을 50자 안팎에서 '...'로 잘라 돌려주므로(2026-10-29 확인) 앞부분이 같으면 같은 제목으로 본다
        exact = [(i, it) for i, it in mine
                 if len(norm(it['title'])) >= 20 and (ft.startswith(norm(it['title'])) or norm(it['title']).startswith(ft))]
        if exact:
            i, it = exact[0]
            log_no = it['link'].rstrip('/').split('/')[-1].split('?')[0]
            date = it.get('postdate', '')
            date = f'{date[:4]}-{date[4:6]}-{date[6:]}' if len(date) == 8 else ''
            status = '이미 등록됨' if log_no in done_nos else ('찾음(등록 안 함: --dry-run)' if a.dry_run else '찾아서 등록')
            print(f'- {p.name}: {status} · {it["link"]} · {date} · 결과 {total}개 중 {i}번째(순위 아님)')
            if log_no not in done_nos:
                found.append(dict(log_no=log_no, url=it['link'], title=title,   # API 제목은 잘려 있어 앞부분이 같으면 글 파일의 제목을 쓴다
                                  
                                  date=date, file=p.name))
            continue
        near = sorted(((difflib.SequenceMatcher(None, norm(it['title']), ft[:len(norm(it['title']))]).ratio(), it) for _, it in mine),
                      key=lambda x: -x[0])
        if near and near[0][0] >= 0.6:
            r, it = near[0]
            print(f'- {p.name}: 제목이 바뀐 것으로 보이는 후보(유사도 {r:.2f}) {it["link"]} "{html.unescape(re.sub(chr(60)+"[^>]+>", "", it["title"]))[:50]}" → 확인 뒤 sync_published.py --add')
        elif total > 1000:
            print(f'- {p.name}: 판단 불가(결과 {total}개로 1,000개 초과)')
        else:
            print(f'- {p.name}: 색인 대기(결과 {total}개에 내 글 없음). 발행 하루 안에는 흔하다. 내일 다시 실행')
    if found and not a.dry_run:
        append_rows(found)
        print(f'\n장부에 {len(found)}편 등록(match=api, time 비움). 이어서: python scripts/build_index.py')


if __name__ == '__main__':
    main()
