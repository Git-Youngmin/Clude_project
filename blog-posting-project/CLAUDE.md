# CLAUDE.md: 네이버 블로그(건강·의료·보험) 글쓰기 저장소 운영 지침

이 저장소는 한국어 네이버 블로그 글을 쓰고 관리한다. 새 세션은 이 파일부터 읽는다.
이전 대화·계정 메모리·프로젝트 지식은 **없다고 가정한다.** 규칙은 전부 이 저장소의 파일에 있고, **각 규칙은 한 문서에만 적는다**(아래 표의 담당 문서). 다른 문서에는 위치만 가리킨다.

## 글 작성 전 매번 읽는 것
| 순서 | 문서 | 담당 |
|---|---|---|
| 1 | `docs/NAVER_OVERRIDES.md` | 출력 형식, 내용 규칙(금지·필수), 보고 형식, 주제 선정. **원문과 충돌하면 이 문서가 우선** |
| 2 | `docs/SOURCE_POLICY.md` | 출처 등급, 사실 확인 절차, 링크 형식 |
| 3 | `docs/WORKFLOW.md` | 작성 절차, 명령어, 도구 점검, 커밋 |
| 4 | `docs/SEO_GUIDELINE_ORIGINAL.md` | 원문 가이드라인. §6 §7 §9 §10 §14 §15 §16 §22 §23 §24 §26 §31을 **실제로 열어서** 읽는다(기억·요약으로 대체하지 않는다). 수정하지 않는다 |
| 5 | `python scripts/find_articles.py 키워드... --recent 5` | 이미 쓴 글(중복·내부 링크)과 최근 도입·FAQ 확인. `index/ARTICLES.md` 전체는 읽지 않는다 |

필요할 때만 읽는 것: `docs/POST_TEMPLATE_naver.txt`(작성 단계), `index/BACKLOG.md`(주제 고를 때), `docs/DECISIONS_NEEDED.md`(미확정 규칙이 걸릴 때), `reference/`(강의 녹취, **규칙 아님**. 검색해서 필요한 부분만. 계정 다중 운영·계정 매매·저작권 회피·타인 글 복제·정책 우회는 따르지 않고 수익 수치는 검증되지 않은 주장으로 본다)

## 사용자 선호
- 한국어로 답한다. 명확하고 구조적이고 간결하게
- 복잡한 작업은 한 번에 한 단계씩 진행하고, 끝에 다음 단계를 한 줄로 제안
- 읽거나 확인하지 못한 자료는 추정이라고 밝힌다
- 모르는 것은 모른다고 말한다 (지금까지 모든 수정은 사용자가 사실 오류를 짚어서 이뤄졌다)

## 프로젝트 현황 (2026-10-04 기준)
- 블로그: 네이버 `blog.naver.com/hym980610`, 건강·의료·보험 정보 중심. 티스토리는 운영 중단
- 애드포스트 2026-10-02 승인. 일 방문자 약 200명, 평균 체류 약 3분(사용자 제공)
- 방향: 트래픽 기반이 잡혀 고단가(의료·보험 계열) 주제로 점진 이동. 이미 쓴 주제는 제외
- 글 현황: `python scripts/find_articles.py --categories`, 기존 글 검수 기준선: `index/LINT_BASELINE.md`
- 별도 사이트 `k-taxcal.co.kr`(계산기)에 계산기를 올리고 네이버에서 소개글로 연결하는 구조가 있음(소개글 2편 작성). 이 저장소의 직접 범위는 아님

## 파일 구조
```
docs/    NAVER_OVERRIDES.md  SOURCE_POLICY.md  WORKFLOW.md  POST_TEMPLATE_naver.txt  DECISIONS_NEEDED.md
         SEO_GUIDELINE_ORIGINAL.md(수정 금지)  guideline_revision_log.md  course_summary.md
index/   articles.csv  ARTICLES.md(자동 생성)  category_map.csv  BACKLOG.md  LINT_BASELINE.md  keyword_volume.csv
scripts/ lint_post.py  build_index.py  find_articles.py  fetch_page.py  keyword_volume.py  common.py  source_domains.json
posts/   *_naver.txt (글은 여기에만 저장)
reference/ README.md  course_scripts/(강의 녹취 4개, 참고용)
```
