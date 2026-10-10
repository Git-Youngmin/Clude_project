#!/usr/bin/env python3
"""발행된 내 블로그 글 목록(index/published.csv)을 갱신하고, 저장소 글(articles.csv)과 짝지어
status=published, published_url을 채운다.

네이버 블로그(blog.naver.com, rss.blog.naver.com)는 robots.txt로 AI 봇의 자동 접근을 금지하므로
**이 스크립트는 네이버에 접속하지 않는다.** 사용자가 붙여 준 목록만 반영한다.

사용:
  python scripts/sync_published.py --add https://blog.naver.com/hym980610/224... "발행 제목" [--date 2026-10-05]
  python scripts/sync_published.py --import 붙여넣은목록.txt [--dry-run]
    목록 형식: 줄마다 "제목 URL" 또는 "제목" 다음 줄에 "URL" (블로그 글 목록 화면을 복사해 붙여도 된다)
  python scripts/sync_published.py --rematch     published.csv 기준으로 저장소 글과 다시 짝짓기만
- 발행할 때 제목을 바꾼 글이 많아 제목 유사도로 짝짓는다. 점수가 낮으면 자동 기록하지 않고 확인 목록으로 출력한다
- 이미 published_url이 적힌 글(사람이 확인해 적은 짝 포함)은 덮어쓰지 않는다
"""
import argparse, csv, datetime, difflib, email.utils, html, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import file_key

BLOG_ID = 'hym980610'
ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / 'index' / 'published.csv'
ART = ROOT / 'index' / 'articles.csv'
AUTO, REVIEW = 0.72, 0.45   # 자동 기록 기준, 확인 목록 기준


URL_RE = re.compile(r'https?://(?:m\.)?blog\.naver\.com/' + BLOG_ID + r'/(\d+)')


def load_pub():
    if not PUB.exists():
        return []
    with PUB.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def parse_rss(text, default_date):
    """RSS(XML) 원문을 붙여넣은 경우: <item>마다 제목·주소·발행일을 읽는다(발행일은 한국 시간 날짜)."""
    out = []
    for item in re.findall(r'<item>(.*?)</item>', text, re.S):
        m = URL_RE.search(item)
        t = re.search(r'<title>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</title>', item, re.S)
        if not m:
            continue
        d, tm = default_date, ''
        pd = re.search(r'<pubDate>(.*?)</pubDate>', item, re.S)
        if pd:
            try:
                dt = email.utils.parsedate_to_datetime(pd.group(1).strip())
                kst = dt.astimezone(datetime.timezone(datetime.timedelta(hours=9)))
                d, tm = kst.date().isoformat(), kst.strftime('%H:%M')
            except (TypeError, ValueError):
                pass
        out.append({'log_no': m.group(1), 'url': f'https://blog.naver.com/{BLOG_ID}/{m.group(1)}',
                    'title': html.unescape(t.group(1).strip()) if t else '', 'date': d, 'file': '', 'match': '', 'rss': True, 'time': tm})
    return out


def parse_paste(text, date):
    """붙여넣은 목록에서 (글 번호, 제목)을 읽는다. 제목은 같은 줄의 나머지 또는 바로 윗줄. RSS 원문이면 parse_rss."""
    if '<item>' in text:
        return parse_rss(text, date)
    out, prev = [], ''
    for ln in text.splitlines():
        ln = ln.strip()
        m = URL_RE.search(ln)
        if not m:
            if ln:
                prev = ln
            continue
        title = URL_RE.sub('', ln).strip(' |\t-') or prev
        out.append({'log_no': m.group(1), 'url': f'https://blog.naver.com/{BLOG_ID}/{m.group(1)}',
                    'title': title, 'date': date, 'file': '', 'match': ''})
        prev = ''
    return out


def norm(t):
    return re.sub(r'[\s\W_]+', '', t or '')


def score(a, b):
    a, b = norm(a), norm(b)
    seq = difflib.SequenceMatcher(None, a, b).ratio()
    grams = lambda s: {s[i:i + 2] for i in range(len(s) - 1)}
    ga, gb = grams(a), grams(b)
    jac = len(ga & gb) / max(1, len(ga | gb))
    return max(seq, jac * 1.4 if jac > 0.3 else jac)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--add', nargs=2, metavar=('URL', '제목'))
    ap.add_argument('--import', dest='imp', metavar='파일')
    ap.add_argument('--date', default=datetime.date.today().isoformat())
    ap.add_argument('--rematch', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    known = {p['url']: p for p in load_pub()}
    new = []
    if a.add:
        new = parse_paste(f'{a.add[1]} {a.add[0]}', a.date)
    elif a.imp:
        new = parse_paste(pathlib.Path(a.imp).read_text(encoding='utf-8'), a.date)
    elif not a.rematch:
        ap.print_help()
        return
    for p in new:
        if p['url'] in known:
            known[p['url']]['title'] = p['title'] or known[p['url']]['title']
            if p.get('rss'):      # RSS는 발행일이 정확하므로 '11시간 전' 같은 값도 날짜로 바로잡는다
                known[p['url']]['date'] = p['date']
                known[p['url']]['time'] = p.get('time', '')
        else:
            known[p['url']] = p
    print(f'입력 {len(new)}편 · 발행 목록 총 {len(known)}편')
    posts = list(known.values())
    with ART.open(encoding='utf-8-sig') as f:
        rd = csv.DictReader(f)
        cols, rows = rd.fieldnames, list(rd)
    # 이미 published_url이 적힌 글(사람이 확인해 적은 짝 포함)은 그대로 두고 매칭에서 뺀다
    fixed = {r['published_url']: r for r in rows if r.get('published_url')}
    live = [r for r in rows if r['status'] != 'superseded' and not r.get('published_url')]
    for p in posts:
        if p['url'] in fixed:
            p['file'], p['match'] = file_key(fixed[p['url']]['file']), 'manual'
    posts_all, posts = posts, [p for p in posts if p['url'] not in fixed]

    # 발행 글마다 가장 비슷한 저장소 글을 찾는다 (한 저장소 글은 한 발행 글에만)
    pairs = sorted(((score(p['title'], r['title']), i, j) for i, p in enumerate(posts) for j, r in enumerate(live)),
                   reverse=True)
    used_p, used_r, matched = set(), set(), {}
    for s, i, j in pairs:
        if s < REVIEW:
            break
        if i in used_p or j in used_r:
            continue
        used_p.add(i); used_r.add(j)
        matched[i] = (s, live[j])

    auto, review = [], []
    for i, p in enumerate(posts):
        s, r = matched.get(i, (0, None))
        p['file'] = file_key(r['file']) if r else ''
        p['match'] = round(s, 2)
        if r and s >= AUTO:
            auto.append((p, r))
        elif r:
            review.append((p, r))
    unmatched_posts = [p for i, p in enumerate(posts) if i not in matched]
    unmatched_files = [r for j, r in enumerate(live) if j not in used_r]

    print(f'블로그 공개 글 {len(posts_all)}편 (기존 기록 {len(fixed)}편 유지) · 새로 짝지을 저장소 글 {len(live)}편')
    print(f'자동 기록 {len(auto)}편 (유사도 {AUTO} 이상)')
    print(f'\n확인 필요 {len(review)}편 (유사도 {REVIEW}~{AUTO}, 맞으면 articles.csv에 직접 기록)')
    for p, r in review:
        print(f"  {p['match']} | 발행: {p['title'][:40]} | 저장소: {r['title'][:40]} ({file_key(r['file'])}) | {p['url']}")
    print(f'\n저장소에 없는 발행 글 {len(unmatched_posts)}편')
    for p in unmatched_posts:
        print(f"  {p['date']} | {p['title'][:50]} | {p['url']}")
    print(f'\n발행 목록에서 못 찾은 저장소 글 {len(unmatched_files)}편 (미발행이거나 제목이 크게 바뀐 글)')
    for r in unmatched_files:
        print(f"  {r['seq']} | {r['title'][:50]} | {file_key(r['file'])}")

    if a.dry_run:
        return
    with PUB.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['log_no', 'url', 'title', 'date', 'time', 'file', 'match'], extrasaction='ignore', restval='')
        w.writeheader()
        w.writerows(posts_all)
    for p, r in auto:
        r['status'], r['published_url'] = 'published', p['url']
    with ART.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f'\n저장: {PUB.relative_to(ROOT)}, {ART.relative_to(ROOT)} (published {len(auto)}편 기록). '
          f'이어서 python scripts/build_index.py 로 목록을 갱신한다')


if __name__ == '__main__':
    main()
