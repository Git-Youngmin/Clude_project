#!/usr/bin/env python3
"""글 파일을 복사용 전달본으로 바꿔 출력한다. 파일은 바꾸지 않는다.
변환(사용자 지시 2026-10-16: 소제목 앞 화살표 없애기, 태그 라벨 없애기)
  - 줄 맨 앞의 '▶ '(H2), '▷ '(H3) 기호를 지운다. 소제목은 앞뒤 빈 줄로 구분된다
  - '[태그]' 라벨 줄을 지우고 '#태그 #태그' 줄만 남긴다
  - 제목 후보·[제목]·본문 순서는 그대로 둔다
글 파일(posts/*.txt)에는 검수 도구(lint_post, build_index 등)가 소제목을 찾는 데 쓰는 '▶'/'▷'가 계속 남아 있어야 한다.
사용: python scripts/copy_ready.py posts/파일명_naver.txt
"""
import re, sys


def convert(text):
    out = []
    for ln in text.split('\n'):
        if ln.strip() == '[태그]':
            continue
        out.append(re.sub(r'^[▶▷] ', '', ln))
    return re.sub(r'\n{4,}', '\n\n\n', '\n'.join(out)).rstrip('\n') + '\n'


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.stdout.write(convert(open(sys.argv[1], encoding='utf-8').read()))
