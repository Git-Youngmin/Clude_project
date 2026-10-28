#!/usr/bin/env python3
"""README.md가 가리키는 파일·폴더가 실제로 있는지 확인한다(문서를 옮기거나 지웠을 때 목차가 어긋나는 것을 막는다).

사용: python scripts/check_readme.py
README는 규칙 본문 없이 위치만 안내하므로, 이 검사가 통과하면 목차는 현재 구조와 맞다.
"""
import pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
text = (ROOT / 'README.md').read_text(encoding='utf-8')
bad = []
for p in sorted(set(re.findall(r'`(blog-posting-project/[^`\s]+)`', text))):
    if not (ROOT / p).exists():
        bad.append(p)
if bad:
    print('README가 가리키지만 없는 경로:'); [print(' -', b) for b in bad]; sys.exit(1)
print('README 경로 확인 통과')
