"""공통 파서: 네이버 블로그 글(.txt) 구조를 분해한다. (lint_post.py, build_index.py 공용)"""
import re
import unicodedata

URL_RE = re.compile(r'https?://[^\s)\]]+')
TAG_RE = re.compile(r'#[^\s#]+')


def file_key(name):
    """파일명을 NFC로 통일. 맥에서 올린 한글 파일명은 NFD(자모 분리)라 CSV의 NFC 이름과 문자열이 달라진다."""
    return unicodedata.normalize('NFC', name)


def is_heading(line):
    """'▶ 제목' 형태의 H2만 제목으로 인정. '▶ https://...', '▶ [..' 는 본문 줄이다."""
    if not line.startswith('▶ '):
        return False
    rest = line[2:].strip()
    return bool(rest) and not rest.startswith('http') and not rest.startswith('[')


def parse(text):
    d = {'title': '', 'candidates': [], 'tags': [], 'body': '', 'sections': [],
         'faq': None, 'refs': None, 'related': None, 'has_markers': True}
    i_c, i_t, i_g = text.find('[제목 후보]'), text.find('[제목]'), text.find('[태그]')
    if i_c < 0 or i_t < 0 or i_g < 0:
        d['has_markers'] = False
    if i_c >= 0 and i_t > i_c:
        for ln in text[i_c:i_t].splitlines():
            if re.match(r'^\s*\d+\.\s+\S', ln):
                d['candidates'].append(ln.strip())
    if i_t >= 0:
        rest = text[i_t + len('[제목]'):(i_g if i_g > i_t else len(text))]
        lines = rest.split('\n')
        k = 0
        while k < len(lines) and not lines[k].strip():
            k += 1
        if k < len(lines):
            d['title'] = lines[k].strip()
            d['body'] = '\n'.join(lines[k + 1:]).strip('\n')
    if i_g >= 0:
        d['tags'] = TAG_RE.findall(text[i_g:])
    # 섹션 분해
    cur = None
    for ln in d['body'].split('\n'):
        if is_heading(ln):
            cur = {'heading': ln[2:].strip(), 'lines': []}
            d['sections'].append(cur)
        elif cur is not None:
            cur['lines'].append(ln)
    for s in d['sections']:
        h = s['heading']
        if '자주 묻는 질문' in h:
            d['faq'] = s
        elif h.startswith('참고'):
            d['refs'] = s
        elif h.startswith('함께'):
            d['related'] = s   # 내 블로그 글 링크(scripts/related_links.py). 본문 H2로 세지 않는다
    return d


def content_sections(d):
    return [s for s in d['sections'] if s is not d['faq'] and s is not d['refs'] and s is not d['related']]


def related_urls(d):
    if not d['related']:
        return []
    return URL_RE.findall('\n'.join(d['related']['lines']))


def faq_counts(d):
    if not d['faq']:
        return 0, 0
    t = '\n'.join(d['faq']['lines'])
    return len(re.findall(r'^Q\.', t, re.M)), len(re.findall(r'^A\.', t, re.M))


def h3_in(section):
    return sum(1 for ln in section['lines'] if ln.startswith('▷ '))


def first_line(d):
    for ln in d['body'].split('\n'):
        if ln.strip():
            return ln.strip()
    return ''


def char_count(d):
    return len(re.sub(r'\s', '', d['body']))


def ref_urls(d):
    if not d['refs']:
        return []
    return URL_RE.findall('\n'.join(d['refs']['lines']))
