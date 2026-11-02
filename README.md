# Han's Healthy Life 블로그 운영 저장소

네이버 블로그(blog.naver.com/hym980610)의 건강·의료·보험 글을 쓰고, 조회수·광고·키워드 데이터를 쌓아 다음 주제를 고르는 저장소입니다. 모든 작업 파일은 `blog-posting-project/` 안에 있습니다.

> **이 문서는 규칙의 위치만 안내합니다.** 규칙 본문은 아래 표의 담당 문서 한 곳에만 있고(중복 금지 원칙), 여기에는 옮겨 적지 않습니다. 그래서 규칙이 바뀌어도 이 문서는 어긋나지 않습니다.

## 처음 열 때 읽는 순서
1. `blog-posting-project/CLAUDE.md` — 운영 지침 전체의 입구(새 세션 체크리스트, 사용자 선호, 프로젝트 기본 사실)
2. `blog-posting-project/docs/NEXT_STEPS.md` — 지금 상태, 대기 중인 일, 사용자에게 받을 것
3. `blog-posting-project/docs/ROUTINES.md` — "후보 10개", "○○ 써줘", RSS, 조회수 화면 등 요청별 처리 절차

## 규칙은 어디에 있나
| 알고 싶은 것 | 담당 문서 |
|---|---|
| 글 출력 형식, 내용 규칙(금지·필수), 보고 형식, 제목·노출·제재 회피 | `blog-posting-project/docs/NAVER_OVERRIDES.md` |
| 출처 등급, 사실 확인 절차, 링크 형식 | `blog-posting-project/docs/SOURCE_POLICY.md` |
| 글 1편 작성 절차, 명령어, 도구 점검, 커밋 | `blog-posting-project/docs/WORKFLOW.md` |
| 주제 선정 원칙, 후보 표 표기 규칙, 점수와 보정 | `blog-posting-project/docs/TOPIC_SCORING.md` |
| 요청 → 처리 절차(R1~R9) | `blog-posting-project/docs/ROUTINES.md` |
| 글을 Codex에 넘겨 사진 추가·네이버 임시저장하는 구조(draft 인계) | `blog-posting-project/docs/DRAFT_PIPELINE.md` |
| 원문 SEO 가이드라인(수정 금지) | `blog-posting-project/docs/SEO_GUIDELINE_ORIGINAL.md` |
| 아직 정해지지 않은 규칙, 확정된 결정의 근거 | `blog-posting-project/docs/DECISIONS_NEEDED.md` |
| 관찰·점검 결과(규칙이 아닌 기록) | `blog-posting-project/docs/ANALYSIS_LOG.md` |
| 데이터 파일이 무엇이고 누가 갱신하는지 | `blog-posting-project/index/DATA_DICTIONARY.md` |
| 지금 후보 주제 | `blog-posting-project/index/BACKLOG.md` |

## 폴더
- `blog-posting-project/docs/` 규칙·절차·인계·분석 로그
- `blog-posting-project/index/` 글 목록, 발행 목록, 조회수·광고·유입·키워드·보정 데이터
- `blog-posting-project/posts/` 글 파일(`*_naver.txt`)
- `blog-posting-project/drafts/` Codex 인계 대기 공간(꾸러미, 대기열, 작업 지시)
- `blog-posting-project/scripts/` 검수, 색인, 키워드 조회, 점수 계산 도구
- `blog-posting-project/reference/` 참고 자료(규칙 아님)

## 자주 쓰는 명령 (`cd blog-posting-project` 뒤에 실행)
- 글 검수: `python scripts/lint_post.py posts/<파일> --check-variety`
- 복사용 전달본: `python scripts/copy_ready.py posts/<파일>`
- 후보 키워드 조회: `python scripts/keyword_research.py 키워드1 키워드2`
- 기회점수 계산: `python scripts/score_v2.py 키워드1 키워드2`
- Codex 인계 꾸러미 만들기: `python scripts/make_draft_package.py posts/<파일>`
- 발행 주소 등록(공식 검색 API): `python scripts/find_published.py` (`--dry-run`으로 미리 보기)

## 작업 원칙
작업 브랜치는 `main` 하나이고 PR은 쓰지 않습니다. 비밀값(API 키)은 저장소에 넣지 않고 환경 변수로만 씁니다. 자세한 내용은 `blog-posting-project/CLAUDE.md`를 봅니다.
