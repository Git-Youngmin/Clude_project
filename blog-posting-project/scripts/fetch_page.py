#!/usr/bin/env python3
"""웹 페이지를 열어 제목과 본문 텍스트를 출력한다. (WebFetch 도구가 막힌 환경용, 표준 라이브러리만 사용)
사용:
  python scripts/fetch_page.py URL [--grep 키워드] [--max 6000]
- 출처 확인용이다. 출력된 문장을 글에 복사하지 않고 자기 문장으로 다시 쓴다(SOURCE_POLICY §4)
- 자바스크립트로 그리는 페이지는 본문이 비어 나올 수 있다. 그때는 다른 출처를 찾는다
"""
import argparse, html, re, subprocess, sys
from html.parser import HTMLParser

UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36'
SKIP = {'script', 'style', 'noscript', 'svg', 'head', 'nav', 'footer', 'form', 'iframe'}
BLOCK = {'p', 'div', 'br', 'li', 'tr', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article', 'table', 'dd', 'dt'}


class Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.title, self.in_title = [], 0, '', False

    def handle_starttag(self, tag, attrs):
        if tag == 'title':
            self.in_title = True
        if tag in SKIP:
            self.skip += 1
        if tag in BLOCK:
            self.out.append('\n')

    def handle_endtag(self, tag):
        if tag == 'title':
            self.in_title = False
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag in BLOCK:
            self.out.append('\n')

    def handle_data(self, data):
        if self.in_title:
            self.title += data
        elif not self.skip:
            self.out.append(data)


def fetch(url):
    # curl을 쓰는 이유: 프록시·CA 설정이 이미 되어 있고, 일부 국내 사이트가 기본 파이썬 클라이언트를 끊는다
    r = subprocess.run(['curl', '-sSL', '-m', '30', '-A', UA, '-w', '\n%{http_code}', url], capture_output=True)
    if r.returncode:
        sys.exit(f'열기 실패: {r.stderr.decode(errors="replace").strip()}')
    body, _, code = r.stdout.rpartition(b'\n')
    m = re.search(rb'charset=["\']?([\w-]+)', body[:3000], re.I)
    enc = m.group(1).decode() if m else 'utf-8'
    try:
        return code.decode(), body.decode(enc, errors='replace')
    except LookupError:
        return code.decode(), body.decode('utf-8', errors='replace')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('url')
    ap.add_argument('--grep', help='이 키워드가 들어간 줄과 앞뒤 줄만 출력')
    ap.add_argument('--after', help='이 문구가 처음 나오는 줄부터 출력(긴 메뉴를 건너뛸 때)')
    ap.add_argument('--max', type=int, default=6000, help='출력 최대 글자 수')
    a = ap.parse_args()
    code, doc = fetch(a.url)
    p = Text()
    p.feed(doc)
    lines = [re.sub(r'\s+', ' ', ln).strip() for ln in ''.join(p.out).split('\n')]
    lines = [ln for ln in lines if ln]
    print(f'[HTTP {code}] {html.unescape(p.title).strip()}\n{a.url}\n')
    if a.after:
        start = next((i for i, ln in enumerate(lines) if a.after in ln), None)
        lines = lines[start:] if start is not None else [f'(문구 "{a.after}" 없음)']
    if a.grep:
        hit = {j for i, ln in enumerate(lines) if a.grep in ln for j in range(max(0, i - 2), min(len(lines), i + 3))}
        lines = [lines[i] for i in sorted(hit)] or [f'(키워드 "{a.grep}" 없음)']
    text = '\n'.join(lines)
    print(text[:a.max] + (f'\n... (생략, 전체 {len(text)}자)' if len(text) > a.max else ''))


if __name__ == '__main__':
    main()
