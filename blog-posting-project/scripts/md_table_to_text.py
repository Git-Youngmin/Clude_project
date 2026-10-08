#!/usr/bin/env python3
"""마크다운 표(| 로 된 표)를 네이버 블로그에 붙여넣어도 깨지지 않는 줄글 목록으로 바꾼다.

사용: python scripts/md_table_to_text.py posts/파일.txt [--inplace]
  - 2열 표:  '- 첫칸: 둘째칸'
  - 3열 이상: '- 첫칸: 열이름 값 / 열이름 값 ...'
기본은 변환 결과를 화면에 출력하고, --inplace면 파일을 덮어쓴다.
"""
import re, sys


def cells(line):
    return [c.strip() for c in line.strip().strip('|').split('|')]


def is_sep(line):
    return bool(re.fullmatch(r'\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)*\|?\s*', line))


def convert(text):
    lines = text.split('\n')
    out, i = [], 0
    while i < len(lines):
        if lines[i].lstrip().startswith('|') and i + 1 < len(lines) and is_sep(lines[i + 1]):
            head = cells(lines[i]); i += 2
            while i < len(lines) and lines[i].lstrip().startswith('|'):
                row = cells(lines[i]); i += 1
                if len(head) == 2:
                    out.append(f'- {row[0]}: {row[1]}')
                else:
                    rest = ' / '.join(f'{h} {v}' for h, v in zip(head[1:], row[1:]))
                    out.append(f'- {row[0]}: {rest}')
            continue
        out.append(lines[i]); i += 1
    return '\n'.join(out)


if __name__ == '__main__':
    p = sys.argv[1]
    t = open(p, encoding='utf-8').read()
    c = convert(t)
    if '--inplace' in sys.argv:
        open(p, 'w', encoding='utf-8').write(c)
        print(f'변환 완료: {p}')
    else:
        print(c)
