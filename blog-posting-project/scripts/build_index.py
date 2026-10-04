#!/usr/bin/env python3
"""posts/*.txt 를 읽어 index/articles.csv 와 index/ARTICLES.md 를 (재)생성한다.
수동 입력 열(category, series, status, published_url, dup_of, notes)은 기존 CSV 값을 보존한다.
새 글을 쓰고 검수를 통과한 뒤 반드시 실행한다:  python scripts/build_index.py
"""
import csv, pathlib, sys, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import *  # noqa

ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS = ROOT / 'posts'
CSV = ROOT / 'index' / 'articles.csv'
MAP = ROOT / 'index' / 'category_map.csv'
MD = ROOT / 'index' / 'ARTICLES.md'
COLS = ['seq', 'file', 'title', 'category', 'series', 'chars', 'faq', 'h2', 'h3', 'refs', 'has_date',
        'opener', 'status', 'published_url', 'dup_of', 'notes']
MANUAL = ['category', 'series', 'status', 'published_url', 'dup_of', 'notes']
STATUS_HELP = 'written=작성완료(발행여부 미확인) / published=발행됨 / needs-fix=수정필요 / superseded=다른 글로 대체됨'


def read_csv(p):
    if not p.exists():
        return []
    with p.open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def main():
    old = {file_key(r['file']): r for r in read_csv(CSV)}
    cmap = {file_key(r['file']): r for r in read_csv(MAP)}
    files = sorted([p for p in POSTS.glob('*.txt') if not p.name.startswith('_')], key=lambda p: (p.stat().st_mtime, p.name))
    next_seq = max([int(r.get('seq') or 0) for r in old.values()] + [0]) + 1
    rows = []
    for p in files:
        d = parse(p.read_text(encoding='utf-8'))
        q, _ = faq_counts(d)
        cs = content_sections(d)
        name = file_key(p.name)
        o = old.get(name, {})
        m = cmap.get(name, {})
        seq = o.get('seq') or str(next_seq)
        if not o.get('seq'):
            next_seq += 1
        row = {
            'seq': seq, 'file': name, 'title': d['title'],
            'chars': char_count(d), 'faq': q, 'h2': len(cs),
            'h3': sum(h3_in(s) for s in cs), 'refs': len(ref_urls(d)),
            'has_date': 'Y' if re.search(r'20\d\d년\s*\d{1,2}월\s*기준', d['body']) else 'N',
            'opener': first_line(d),
        }
        for k in MANUAL:
            row[k] = o.get(k) or m.get(k) or ('written' if k == 'status' else '')
        rows.append(row)
    rows.sort(key=lambda r: int(r['seq']))
    with CSV.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)

    # 사람이 읽는 목록
    live = [r for r in rows if r['status'] != 'superseded']
    by = collections.defaultdict(list)
    for r in live:
        by[r['category'] or '미분류'].append(r)
    out = ['# 글 목록 (자동 생성: python scripts/build_index.py)', '',
           f'- 전체 파일 {len(rows)}개, 대체된 파일 제외 {len(live)}편',
           f'- status 값: {STATUS_HELP}',
           '- 글을 쓰기 전에 반드시 이 목록에서 중복·유사 주제와 내부 링크 대상(실제 존재하는 글)을 확인한다', '']
    for cat in sorted(by, key=lambda c: (-len(by[c]), c)):
        out += [f'## {cat} ({len(by[cat])}편)', '', '| seq | 제목 | 파일 | 시리즈 | 참고링크 | 날짜표기 | 상태 |', '|---|---|---|---|---|---|---|']
        for r in by[cat]:
            out.append(f"| {r['seq']} | {r['title']} | `{r['file']}` | {r['series']} | {r['refs'] or '없음'} | {r['has_date']} | {r['status']} |")
        out.append('')
    sup = [r for r in rows if r['status'] == 'superseded']
    if sup:
        out += ['## 대체된 파일(참고용)', '']
        out += [f"- `{r['file']}` → 대체: `{r['dup_of']}`" for r in sup]
    MD.write_text('\n'.join(out) + '\n', encoding='utf-8')
    print(f'index 갱신: 파일 {len(rows)}개 (대체 제외 {len(live)}편) → {CSV.relative_to(ROOT)}, {MD.relative_to(ROOT)}')


if __name__ == '__main__':
    main()
