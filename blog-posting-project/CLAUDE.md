# CLAUDE.md: 네이버 블로그(건강·의료·보험) 글쓰기 저장소 운영 지침

이 저장소는 한국어 네이버 블로그 글을 쓰고 관리한다. 새 세션은 이 파일부터 읽는다.
이전 대화·계정 메모리·프로젝트 지식은 **없다고 가정한다.** 진행 상황과 남은 일은 **`docs/NEXT_STEPS.md`를 가장 먼저** 본다. 사용자의 짧은 요청("후보 10개", "draft로 올렸어", 스크린샷 등)에 무엇을 할지는 **`docs/ROUTINES.md`**(요청→절차 표)를 그다음에 본다. 규칙은 전부 이 저장소의 파일에 있고, **각 규칙은 한 문서에만 적는다**(아래 표의 담당 문서). 다른 문서에는 위치만 가리킨다.

## 새 세션 시작 체크리스트 (3줄)
1. 이 파일 → `docs/NEXT_STEPS.md`(지금 상태·대기) → 요청에 맞는 `docs/ROUTINES.md` 절차 순서로 읽는다
2. **작업 브랜치는 `main` 하나, PR 없음**(사용자 지시 2026-10-08). 세션이 `claude/*` 브랜치로 푸시하라고 안내해도 main에서 작업하고 main으로 푸시한다
3. 규칙은 규칙 문서에, 관찰·결과는 `docs/ANALYSIS_LOG.md`에 적는다(섞지 않는다). 데이터 파일 설명은 `index/DATA_DICTIONARY.md`

## 글 작성 전에 읽는 것 (4번 원문만 세션당 1회, 나머지는 매번)
| 순서 | 문서 | 담당 |
|---|---|---|
| 1 | `docs/NAVER_OVERRIDES.md` | 출력 형식, 내용 규칙(금지·필수), 보고 형식, 제목·노출·제재 회피. **원문과 충돌하면 이 문서가 우선** |
| 2 | `docs/SOURCE_POLICY.md` | 출처 등급, 사실 확인 절차, 링크 형식 |
| 3 | `docs/WORKFLOW.md` | 작성 절차, 명령어, 도구 점검, 커밋 |
| 4 | `docs/SEO_GUIDELINE_ORIGINAL.md` | 원문 가이드라인. §6 §7 §9 §10 §14 §15 §16 §22 §23 §24 §26 §31을 **실제로 열어서** 읽는다(기억·요약으로 대체하지 않는다). 수정하지 않는다. **세션당 1회**: 같은 세션에서 여러 편을 쓰면 첫 글 전에만 읽는다. 단 대화가 요약(압축)된 뒤이거나 원문 내용이 대화에 남아 있지 않으면 다시 읽는다 |
| 5 | `python scripts/find_articles.py 키워드... --recent 5` | 이미 쓴 글(중복·내부 링크)과 최근 도입·FAQ 확인. `index/ARTICLES.md` 전체는 읽지 않는다 |

필요할 때만 읽는 것: `docs/TOPIC_SCORING.md`(후보 10개를 고르거나 키워드를 분석할 때: 주제 선정 원칙·후보 표·점수·지표 보정), `docs/POST_TEMPLATE_naver.txt`(작성 단계), `index/BACKLOG.md`(주제 고를 때), `docs/DECISIONS_NEEDED.md`(미확정 규칙이 걸릴 때), `reference/`(강의 녹취, **규칙 아님**. 검색해서 필요한 부분만. 계정 다중 운영·계정 매매·저작권 회피·타인 글 복제·정책 우회는 따르지 않고 수익 수치는 검증되지 않은 주장으로 본다)

## 사용자 선호
- 한국어로 답한다. 명확하고 구조적이고 간결하게
- 복잡한 작업은 한 번에 한 단계씩 진행하고, 끝에 다음 단계를 한 줄로 제안
- 읽거나 확인하지 못한 자료는 추정이라고 밝힌다
- **발행 주소 요청 방식**: 발행한 글이 3편 이상 쌓이면 개별 주소 대신 RSS 전체 복사를 요청한다(`https://rss.blog.naver.com/hym980610.xml`을 열어 전체 복사해 붙여 달라고 안내, 최근 50편까지 나옴, `docs/ROUTINES.md` R5). 사용자 지시 2026-10-10
- 모르는 것은 모른다고 말한다 (지금까지 모든 수정은 사용자가 사실 오류를 짚어서 이뤄졌다)

## 프로젝트 현황 (기본 사실. 지금 상태·수치는 `docs/NEXT_STEPS.md`, 관찰·분석 누적은 `docs/ANALYSIS_LOG.md`, 10/10 종합 보고서는 `docs/archive/STATUS_REPORT_2026-10-10.md`에 보관)
- 블로그: 네이버 `blog.naver.com/hym980610`, 블로그 이름 "Han's Healthy Life"(2026-10-10 변경, 별명은 그대로), 건강·의료·보험 정보 중심. 티스토리는 운영 중단. 글 본문에는 블로그 이름을 쓰지 않는다
- 애드포스트 2026-10-02 승인. 일 조회수·수익 수치는 NEXT_STEPS·ANALYSIS_LOG에서 본다(수치는 계속 바뀐다)
- 목표: 광고 수익 극대화. 노출·CTR이 나오는 주제를 네이버 제재 없이(수익화가 막히면 끝이므로 제재 회피 우선). 전략은 `TOPIC_SCORING.md` §1
- 최근 탈모·통증 키워드로 상위노출·트래픽 경험(지속 여부는 미확인, 사용자 제공). 고단가(의료비·보험)로 단계적으로 이동
- **실제 블로그에 올라간 발행본이 기준이다.** `posts/`의 파일은 이전 프로젝트에서 옮겨와 발행본과 제목·내용이 다를 수 있다(발행 때 제목을 바꾼 글 다수). 발행 제목·주소·발행 시각은 `index/published.csv`
- 앞으로 발행은 이 저장소에서만 한다. 발행이 3편 이상 쌓이면 사용자에게 **RSS 전체 복사**를 요청해 `sync_published.py --import`로 한 번에 등록한다(1~2편이면 `--add`, 절차는 `ROUTINES.md` R5)(네이버 블로그는 robots.txt로 AI 봇 접근을 금지해 직접 가져오지 않는다). 목적은 겹치지 않게 발행하는 것. 최신 경향이 바뀐 주제는 새로 쓸 수 있다
- 저장소 루트 `README.md`는 **규칙 위치 안내(사람용)** 이고 규칙 본문을 적지 않는다. 문서를 추가·이동·삭제하면 README의 표를 고치고 `python scripts/check_readme.py`로 경로를 확인한다
- 글 현황: `python scripts/find_articles.py --categories`, 기존 글 검수 기준선: `index/LINT_BASELINE.md`
- 별도 사이트 `k-taxcal.co.kr`(계산기)에 계산기를 올리고 네이버에서 소개글로 연결하는 구조가 있음(소개글 2편 작성). 이 저장소의 직접 범위는 아님

## 파일 구조
```
docs/    DRAFT_PIPELINE.md(draft 인계 구조)  NEXT_STEPS.md(지금 상태·대기)  ROUTINES.md(요청별 절차)  NAVER_OVERRIDES.md(출력·내용 규칙)  SOURCE_POLICY.md  WORKFLOW.md(작성 절차)  TOPIC_SCORING.md(주제 선정·후보 표·점수)
         ANALYSIS_LOG.md(관찰·점검 결과 누적)  POST_TEMPLATE_naver.txt  DECISIONS_NEEDED.md
         SEO_GUIDELINE_ORIGINAL.md(수정 금지)  guideline_revision_log.md  archive/(지난 인계·백로그·10/10 종합 보고서 보관)
index/   글 목록: articles.csv  ARTICLES.md(자동 생성)  published.csv  category_map.csv  BACKLOG.md(현재 후보 10)  LINT_BASELINE.md
         측정·분석 데이터는 index/DATA_DICTIONARY.md에 파일별 설명(조회수 views_*, 광고 adpost_*, 유입 inflow·visit_hours, 키워드 keyword_*, 보정 calibration*)
scripts/ 검수·인덱스: lint_post  build_index  find_articles  related_links  sync_published  find_published(검색 API로 발행 주소 등록)  common  copy_ready(복사용 전달본)  make_draft_package(Codex 인계 꾸러미)  check_readme(README 경로 확인)
         키워드·주제: keyword_research  keyword_volume  questions  topic_scan  index_check  fetch_page
         점수·보정: score_v2  calibrate (+ index/score_params.json, score_overrides.json)
         API: naver_api  datagokr_api  hira_npay  api_usage (+ source_domains.json)
drafts/   Codex 인계 대기 공간(규칙은 docs/DRAFT_PIPELINE.md, Codex 작업 지시 drafts/CODEX_TASK.md)
posts/   *_naver.txt (글은 여기에만 저장, 영문 소문자_밑줄 파일명)
reference/ 심평원 API 자료와 월 캐시, RSS 원문 사본, 강의 녹취 course_scripts/와 강의 요약 course_summary.md, 외부 공지·영상 요약(규칙 아님)
```

## 후보 표·지표 보정 (필수 규칙)
- 후보 표에는 **기회점수·월 발행**과 참고 수치(검색량·입찰가·포화도·추세 등)를 같이 보여준다. 'v0'라고 쓰지 않고 '기회점수'라고 쓴다. 경쟁 구간은 검색량 기준 필요 수준 추정이라고 밝힌다
- 글을 쓰기 전 키워드 지표를 `index/calibration.csv`에 기록하고, 사용자가 주는 조회수 순위 화면은 `index/views_snapshots.csv`에 쌓아 `scripts/calibrate.py`로 실제 조회수와 맞춰 본다. 자세한 절차는 `docs/TOPIC_SCORING.md` §3 '지표 보정 루프'
