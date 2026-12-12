#!/usr/bin/env python3
"""글 파일(posts/*_naver.txt)로 Codex 인계용 draft 꾸러미(drafts/<slug>/)를 만든다. 규칙은 docs/DRAFT_PIPELINE.md.

사용:
  python scripts/make_draft_package.py posts/파일명_naver.txt [--slug 이름] [--force]

만드는 것(모두 자동 생성물이라 손으로 고치지 않는다. 글을 고치려면 posts/ 파일을 고치고 다시 실행한다)
  title.txt        올릴 제목([제목] 줄)
  body.txt         본문(첫 문단부터 참고 자료까지. 제목 후보·태그 제외, 소제목 기호 ▶▷ 제거)
  tags.txt         태그 줄(#태그 #태그)
  meta.json        제목 후보 5개, 태그, 소제목 목록(단계·종류), 내부 링크, 참고 자료, 원본 파일
  image_brief.md   본문 사진 n장의 위치·주제·대체 텍스트·금지 사항
  status.json      진행 상태(처음은 ready_for_codex)
drafts/queue.csv 에 한 줄을 넣거나 갱신한다. 검수(lint_post.py)에 ERROR가 있으면 만들지 않는다.
"""
import argparse, csv, datetime, io, json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import copy_ready

KST = datetime.timezone(datetime.timedelta(hours=9))
SPECIAL = {'자주 묻는 질문': 'faq', '함께 읽어보면 좋은 글': 'related', '참고 자료': 'refs'}
URL = re.compile(r'^https?://\S+$')


def now():
    return datetime.datetime.now(KST).strftime('%Y-%m-%d %H:%M')


def parse(text):
    lines = text.split('\n')
    cands, title, tags, i = [], '', '', 0
    idx = {ln.strip(): n for n, ln in enumerate(lines) if ln.strip() in ('[제목 후보]', '[제목]', '[태그]')}
    for ln in lines[idx['[제목 후보]'] + 1:idx['[제목]']]:
        m = re.match(r'^\d+\.\s*(.+)$', ln.strip())
        if m:
            cands.append(m.group(1).strip())
    for ln in lines[idx['[제목]'] + 1:]:
        if ln.strip():
            title = ln.strip()
            break
    tag_lines = [ln.strip() for ln in lines[idx['[태그]'] + 1:] if ln.strip()]
    tags = tag_lines[0] if tag_lines else ''
    start = idx['[제목]'] + 1
    while not lines[start].strip():
        start += 1
    start += 1                                   # 제목 줄 다음
    while not lines[start].strip():
        start += 1
    body = lines[start:idx['[태그]']]
    return cands, title, tags, body


def headings(body):
    out = []
    for ln in body:
        m = re.match(r'^([▶▷]) (.+)$', ln)
        if m:
            lvl = 2 if m.group(1) == '▶' else 3
            out.append(dict(level=lvl, text=m.group(2).strip(), kind=SPECIAL.get(m.group(2).strip(), 'content')))
    return out


def link_blocks(body, head):
    """'함께 읽어보면 좋은 글'과 '참고 자료' 아래의 (제목, 주소) 쌍을 모은다."""
    sec, buf, out = None, '', {'related': [], 'refs': []}
    for ln in body:
        m = re.match(r'^[▶▷] (.+)$', ln)
        if m:
            sec = SPECIAL.get(m.group(1).strip())
            buf = ''
            continue
        s = ln.strip()
        if sec in out and s:
            if URL.match(s):
                out[sec].append(dict(title=buf, url=s))
                buf = ''
            else:
                buf = s
    return out


def brief(slug, title, heads, n):
    h2 = [h['text'] for h in heads if h['level'] == 2 and h['kind'] in ('content', 'faq')]
    picks = []
    if h2:
        step = max(1, len(h2) / max(1, n))
        for k in range(n):
            picks.append(h2[min(len(h2) - 1, int(k * step))])
    seen, uniq = set(), []
    for p in picks:
        if p not in seen:
            seen.add(p); uniq.append(p)
    rows = '\n'.join(f'| {i} | `img{i}.png` | ' + (f'"{uniq[i-1]}" 구간 설명을 모두 마친 뒤, 다음 대제목 앞 | {uniq[i-1][:40]} | {uniq[i-1][:60]} |' if i <= len(uniq) else '본문의 관련 문단 뒤에 중복되지 않게 배치(수동 지정) | 본문 내용에 맞는 주제 | 실제 이미지에 맞게 작성 |') for i in range(1, n + 1))
    return f"""# 사진 지시서: {slug}

이 파일은 자동 생성물이다(`scripts/make_draft_package.py`). 규칙은 `docs/DRAFT_PIPELINE.md`.

## 글
- 제목: {title}

## 만들 사진
| 번호 | 파일 이름 | 넣는 위치 | 주제 힌트 | 대체 텍스트 제안 |
|---|---|---|---|---|
{rows}

## 스타일
- 기존 발행 글처럼 흰색·연한 파랑 바탕에 남색 제목을 쓰고, 각 주제의 증상 위치·발생 과정·검사·치료·생활 습관을 보여 주는 큰 삽화나 도식을 중심에 둔다. 3~4개 설명 상자에 각각 대응하는 작은 그림을 넣고 글은 짧은 라벨과 핵심 설명 위주로 쓴다. 각 이미지의 그림과 수치는 본문의 공식 출처와 대조한다.
- 정사각형 1:1(권장 1024×1024px). 본문 폭에 맞추고 모바일 가독성을 확인한다. 첫 이미지를 대표로 설정한다. PNG 또는 JPG, 한 장 5MB 이하.

## 금지
- 실제 사람 얼굴, 실제 병원·약국·브랜드·제품 로고, 연예인·유명인
- 확인되지 않은 의학적 주장·수치, 가짜 차트, 전후 비교. 이미지의 한글과 수치는 해당 본문 및 근거와 대조하고 오탈자를 검수한다.
- 질환 부위를 자극적으로 묘사한 이미지(상처·피 등). 설명용 단순 도식이나 중립적인 장면만 쓴다
- 글 본문·제목·태그를 고치는 것(문제가 있으면 `status.json`의 notes에 적고 멈춘다)
"""


def update_queue(slug, kw, src):
    path = ROOT / 'drafts' / 'queue.csv'
    rows = []
    if path.exists():
        rows = list(csv.reader(open(path, encoding='utf-8-sig', newline='')))
    head = ['slug', 'keyword', 'state', 'owner', 'updated', 'source_post']
    if not rows or rows[0] != head:
        rows = [head] + [r for r in rows[1:]]
    rows = [r for r in rows if not r or r[0] != slug]
    rows.append([slug, kw, 'ready_for_codex', 'codex', now(), src])
    buf = io.StringIO(newline='')
    csv.writer(buf, lineterminator='\n').writerows(rows)
    path.write_bytes(('﻿' + buf.getvalue()).encode('utf-8'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('post')
    ap.add_argument('--slug')
    ap.add_argument('--images', type=int, default=5, choices=[5])
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()
    src = pathlib.Path(a.post)
    src = src if src.is_absolute() else ROOT / a.post
    slug = a.slug or re.sub(r'_naver\.txt$', '', src.name)
    lint = subprocess.run([sys.executable, str(ROOT / 'scripts' / 'lint_post.py'), str(src), '--check-variety'],
                          capture_output=True, text=True, cwd=ROOT)
    if 'ERROR' in lint.stdout:
        sys.exit('검수 ERROR가 있어 꾸러미를 만들지 않는다:\n' + lint.stdout)
    text = src.read_text(encoding='utf-8')
    cands, title, tags, body = parse(text)
    heads = headings(body)
    links = link_blocks(body, heads)
    problems = []
    if len(cands) != 5: problems.append(f'제목 후보가 {len(cands)}개')
    if title not in cands: problems.append('[제목]이 후보 5개 안에 없음')
    tag_list = [t for t in tags.split() if t.startswith('#')]
    if len(tag_list) != 5: problems.append(f'태그가 {len(tag_list)}개')
    if len(links['related']) != 2: problems.append(f'함께 읽어보면 좋은 글 {len(links["related"])}편')
    if len(links['refs']) < 2: problems.append('참고 자료 2개 미만')
    if problems:
        sys.exit('꾸러미 점검 실패: ' + ', '.join(problems))
    out = ROOT / 'drafts' / slug
    if out.exists() and not a.force:
        sys.exit(f'{out} 가 이미 있다. 다시 만들려면 --force (images/와 status.json은 보존하지 않고 status는 다시 ready_for_codex가 된다)')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'images').mkdir(exist_ok=True)
    keep = out / 'images' / '.gitkeep'
    if not keep.exists():
        keep.write_text('', encoding='utf-8')
    body_txt = copy_ready.convert('\n'.join(body))
    (out / 'title.txt').write_text(title + '\n', encoding='utf-8')
    (out / 'body.txt').write_text(body_txt, encoding='utf-8')
    (out / 'tags.txt').write_text(' '.join(tag_list) + '\n', encoding='utf-8')
    meta = dict(slug=slug, source_post=f'posts/{src.name}', title=title, title_candidates=cands, tags=tag_list,
                category_hint='건강 정보(발행 때 사용자가 에디터에서 최종 선택)', headings=heads,
                internal_links=links['related'], references=links['refs'], generated=now())
    (out / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (out / 'image_brief.md').write_text(brief(slug, title, heads, a.images), encoding='utf-8')
    status = dict(slug=slug, state='ready_for_codex',
                  history=[dict(state='ready_for_codex', at=now(), by='claude')],
                  codex=dict(images_done=False, draft_saved=False, tags_entered=None, notes=''))
    (out / 'status.json').write_text(json.dumps(status, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    update_queue(slug, title.split(',')[0].strip(), f'posts/{src.name}')
    print(f'drafts/{slug}/ 만듦: title.txt body.txt tags.txt meta.json image_brief.md status.json (state=ready_for_codex)')
    print(f'본문 {len(body_txt)}자, 소제목 {len(heads)}개, 내부 링크 {len(links["related"])}편, 참고 {len(links["refs"])}개')


if __name__ == '__main__':
    main()
