# 네이버 블로그 글쓰기 저장소 시작 패키지

클로드코드(GitHub 연결 클라우드 세션)에서 이 작업을 이어가기 위한 초안이다. 지금까지 대화에서 쌓인 규칙을 파일로 옮겼다.

## 들어 있는 것
| 경로 | 내용 |
|---|---|
| `CLAUDE.md` | 새 세션이 가장 먼저 읽는 운영 지침 |
| `docs/SEO_GUIDELINE_ORIGINAL.md` | **원문 가이드라인(내용 수정 없음, 확장자만 .md)** |
| `docs/NAVER_OVERRIDES.md` | 원문과 다른 점 + 대화에서 추가된 규칙 |
| `docs/SOURCE_POLICY.md` | 출처 등급, 확인 절차, 과거 사례 |
| `docs/WORKFLOW.md`, `docs/POST_TEMPLATE_naver.txt` | 작성 절차, 글 뼈대 |
| `docs/DECISIONS_NEEDED.md` | **사용자가 정해야 할 11가지** |
| `index/` | 글 목록 72편, 백로그, 검수 기준선 |
| `scripts/` | 검수·인덱스 스크립트(파이썬 표준 라이브러리만 사용) |
| `posts/` | 지금까지 쓴 글 74개 파일(대체 2개 포함) |
| `reference/` | 참고용 강의 녹취 4개(규칙 아님, 필요할 때만 검색해서 읽기) |

## 올리기 전에
1. **비공개(private) 저장소로 만든다.** `docs/course_summary.md`는 강의 자료를 요약한 파일이라 공개하면 안 된다
2. 강의 PDF는 올리지 않았다(대부분 이미지 파일이거나 비어 있음). 키워드 자료 2개를 쓰려면 텍스트로 옮긴 `reference/keyword_lists.md`가 필요하다
3. `docs/DECISIONS_NEEDED.md`의 #1(FAQ 개수), #2(도입 변주), #4(분량)를 먼저 정하면 규칙이 확정된다

## 첫 세션에서 시킬 것 (순서대로)
1. "`CLAUDE.md`를 읽고, 웹 검색과 페이지 열기가 되는지 먼저 확인해줘"
2. "`python scripts/lint_post.py posts/silson24_claim_naver.txt --check-variety`를 실행해서 도구가 도는지 확인해줘"
3. "`index/BACKLOG.md`에서 한 주제를 골라 `docs/WORKFLOW.md` 순서로 써줘"

## 알아둘 것
- 글 품질의 큰 부분은 **글마다 하던 웹 검색과 교차검증**이다. 세션에서 웹 접근이 막혀 있으면 같은 품질이 나오지 않는다
- 네이버 블로그 페이지는 외부 도구로 열리지 않았다(차단). 발행·조회수 확인은 사용자가 붙여준 화면으로 한다
- 검수 스크립트는 형식 위반을 잡을 뿐이다. 사실 정확성은 사람이 보고 검증해야 한다
- 이 패키지의 글 74개 파일은 **발행 여부가 확인되지 않은 상태**(`status=written`)다. 발행하면 `articles.csv`의 `status`, `published_url`을 채운다
