#!/usr/bin/env python3
"""웹 페이지를 열어 제목과 본문 텍스트를 출력한다. (WebFetch 도구가 막힌 환경용, 표준 라이브러리만 사용)
사용:
  python scripts/fetch_page.py URL [--grep 키워드] [--after 문구] [--max 4000] [--full]
- 기본으로 메뉴·헤더·푸터·배너 등 본문이 아닌 영역을 걸러낸다. 본문이 빠져 보이면 --full
- 토큰 절약: 필요한 부분만 보려면 --grep(키워드 주변 줄) 또는 --after(그 문구부터)를 쓴다
- 출처 확인용이다. 출력된 문장을 글에 복사하지 않고 자기 문장으로 다시 쓴다(SOURCE_POLICY §4)
- 자바스크립트로 그리는 페이지는 본문이 비어 나올 수 있다. 그때는 다른 출처를 찾는다
- 열기 전에 그 사이트의 robots.txt를 확인한다. 자동 접근이 막힌 페이지(또는 AI 봇을 막은 사이트)는 열지 않는다.
  예: 국민건강보험공단 /nhis/ 경로, 네이버 블로그. 그때는 같은 내용의 다른 공식 출처(보도자료·고시·정책브리핑)를
  찾거나, 사용자에게 화면 내용을 붙여 달라고 요청한다
"""
import argparse, html, re, subprocess, sys, time
import urllib.parse, urllib.robotparser
from html.parser import HTMLParser

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
SKIP_TAGS = {'script', 'style', 'noscript', 'svg', 'head', 'nav', 'footer', 'aside', 'iframe',
             'button', 'select', 'template'}
# id/class에 이 단어가 들어간 요소는 메뉴·배너로 보고 건너뛴다 (국내 공공·언론 사이트에서 흔한 이름)
SKIP_ATTR = re.compile(r'(^|[\s_-])(gnb|lnb|snb|nav|menu|sitemap|footer|header|banner|popup|quick|skip|breadcrumb|'
                       r'location|util|share|sns|related|aside|sidebar|top_?btn|login|search|lang|family|copyright)'
                       r'([\s_-]|$)', re.I)
# 본문 영역 이름이면 위 단어가 함께 있어도 건너뛰지 않는다 (예: id="cms-content" class="cms-search")
KEEP_ATTR = re.compile(r'content|article|view|main|body', re.I)
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'}
BLOCK = {'p', 'div', 'br', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article', 'table', 'dd', 'dt',
         'th', 'td', 'ul', 'ol'}


class Text(HTMLParser):
    def __init__(self, full=False):
        super().__init__(convert_charrefs=True)
        self.full, self.out, self.title, self.in_title = full, [], '', False
        self.stack = []      # (tag, 이 요소에서 건너뛰기 시작했는지)
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag == 'title':
            self.in_title = True
        if tag in BLOCK:
            self.out.append('\n')
        if tag in VOID:
            return
        a = dict(attrs)
        name = f"{a.get('id') or ''} {a.get('class') or ''}"
        start = tag in SKIP_TAGS or (not self.full and bool(SKIP_ATTR.search(name)) and not KEEP_ATTR.search(name))
        if tag in ('script', 'style', 'head', 'noscript', 'svg', 'template'):
            start = True
        self.stack.append((tag, start))
        if start:
            self.skip += 1

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag in BLOCK:
            self.out.append('\n')
        if tag in VOID or not any(t == tag for t, _ in self.stack):
            return
        while self.stack:   # 닫히지 않은 안쪽 태그까지 함께 정리
            t, started = self.stack.pop()
            if started:
                self.skip -= 1
            if t == tag:
                break

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def robots_allowed(url):
    """사용자 요청으로 여는 AI 도구(Claude-User) 기준. AI 크롤러(ClaudeBot)를 막은 경로도 열지 않는다(보수적)."""
    u = urllib.parse.urlsplit(url)
    r = subprocess.run(['curl', '-sSL', '-m', '15', '-A', UA, '-w', '\n%{http_code}', f'{u.scheme}://{u.netloc}/robots.txt'],
                       capture_output=True)
    body, _, code = r.stdout.decode('utf-8', errors='replace').rpartition('\n')
    if r.returncode or code != '200':
        return True, ''          # robots.txt가 없으면 제한 없음으로 본다
    rp = urllib.robotparser.RobotFileParser()
    rp.parse(body.splitlines())
    for ua in ('Claude-User', 'ClaudeBot'):
        if not rp.can_fetch(ua, url):
            return False, ua
    return True, ''


def fetch(url):
    # curl을 쓰는 이유: 프록시·CA 설정이 이미 되어 있고, 일부 국내 사이트가 기본 파이썬 클라이언트를 끊는다
    for attempt in range(2):   # 공공기관 사이트에서 연결이 간헐적으로 끊겨 한 번만 재시도
        r = subprocess.run(['curl', '-sSL', '-m', '30', '-A', UA, '-w', '\n%{http_code}', url], capture_output=True)
        if not r.returncode:
            break
        if attempt == 0:
            time.sleep(3)
    else:
        sys.exit(f'열기 실패: {r.stderr.decode(errors="replace").strip()}')
    body, _, code = r.stdout.rpartition(b'\n')
    m = re.search(rb'charset=["\']?([\w-]+)', body[:3000], re.I)
    enc = m.group(1).decode() if m else 'utf-8'
    try:
        return code.decode(), body.decode(enc, errors='replace')
    except LookupError:
        return code.decode(), body.decode('utf-8', errors='replace')


def to_lines(doc, full):
    p = Text(full)
    p.feed(doc)
    lines, seen = [], set()
    for ln in ''.join(p.out).split('\n'):
        ln = re.sub(r'\s+', ' ', ln).strip()
        if not ln or (not full and ln in seen and len(ln) < 40):   # 반복되는 짧은 줄(메뉴·버튼) 제거
            continue
        seen.add(ln)
        lines.append(ln)
    return html.unescape(p.title).strip(), lines


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--grep', help='이 키워드가 들어간 줄과 앞뒤 줄만 출력')
    ap.add_argument('--after', help='이 문구가 처음 나오는 줄부터 출력')
    ap.add_argument('--max', type=int, default=4000, help='출력 최대 글자 수(기본 4000)')
    ap.add_argument('--full', action='store_true', help='메뉴 걸러내기를 끄고 페이지 전체 텍스트 출력')
    a = ap.parse_args()
    ok, ua = robots_allowed(a.url)
    if not ok:
        sys.exit(f'열지 않음: 이 사이트의 robots.txt가 이 경로의 자동 접근({ua})을 막고 있습니다.\n'
                 f'→ 같은 내용의 다른 공식 출처(보도자료·고시 PDF·정책브리핑)를 찾거나, 사용자에게 화면 내용을 붙여 달라고 요청하세요.\n'
                 f'  (참고 자료 링크로 주소를 거는 것은 문제없습니다)')
    code, doc = fetch(a.url)
    title, lines = to_lines(doc, a.full)
    if not a.full and sum(len(x) for x in lines) < 200:   # 걸러내기가 본문까지 지운 경우 대비
        title, lines = to_lines(doc, True)
        print('(본문이 거의 없어 걸러내기 없이 출력)')
    print(f'[HTTP {code}] {title}\n{a.url}\n')
    if a.after:
        start = next((i for i, ln in enumerate(lines) if a.after in ln), None)
        lines = lines[start:] if start is not None else [f'(문구 "{a.after}" 없음)']
    if a.grep:
        hit = {j for i, ln in enumerate(lines) if a.grep in ln for j in range(max(0, i - 2), min(len(lines), i + 3))}
        lines = [lines[i] for i in sorted(hit)] or [f'(키워드 "{a.grep}" 없음)']
    text = '\n'.join(lines)
    print(text[:a.max] + (f'\n... (생략, 전체 {len(text)}자. --after/--grep으로 범위를 좁히세요)' if len(text) > a.max else ''))


if __name__ == '__main__':
    main()
