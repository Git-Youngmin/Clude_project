# CLAUDE.md: 네이버 블로그(건강·의료·보험) 글쓰기 저장소 운영 지침

이 저장소는 한국어 네이버 블로그 글을 쓰고 관리한다. 새 세션은 이 파일부터 읽는다.
이전 대화·계정 메모리·프로젝트 지식은 **없다고 가정한다.** 규칙은 전부 이 저장소의 파일에 있다.

## 읽는 순서 (글 작성 전 매번)
1. `docs/NAVER_OVERRIDES.md`: 출력 형식과 규칙. **원문과 충돌하면 이 문서가 우선**
2. `docs/SOURCE_POLICY.md`: 출처 등급과 확인 절차
3. `docs/WORKFLOW.md`: 작성 절차와 점검표
4. `docs/SEO_GUIDELINE_ORIGINAL.md`: 원문 가이드라인(§6 §7 §9 §10 §14 §15 §16 §22 §23 §24 §26 §31을 **실제로 열어서** 읽는다. 기억·요약으로 대체하지 않는다). 이 파일은 수정하지 않는다
5. `index/ARTICLES.md`: 이미 쓴 글(중복·내부 링크 확인), `index/BACKLOG.md`: 후보
6. `docs/DECISIONS_NEEDED.md`: 사용자 결정 대기 항목(기본 동작 포함)
7. `reference/`: 강의 녹취 등 **참고용**. 규칙이 아니며, 필요할 때만 검색해서 읽는다(통째로 읽지 않는다)

## 하지 않는 것
- 확인하지 않은 수치·제도·가격·의학 정보를 기억으로 쓰기 (**먼저 검색하고 원문을 연다**)
- 지어낸 경험·후기·통계, 써보지 않은 제품 추천, 모델명·순위 추천
- 존재하지 않는 글을 "앞서 정리한 글"로 언급하기 (`index/ARTICLES.md`에 있는 글만)
- 의료·금융 주제에서 진단·치료 지시, 가입·해지·전환·복용 중단 권유
- SEO 콘텐츠 농장·AI 생성으로 보이는 사이트, 제휴 문구 사이트를 참고 링크로 쓰기
- 마크다운 사용(네이버 에디터는 `▶` `▷`만), 한글 파일명, `posts/` 밖에 글 저장
- 검색량을 추측으로 말하기 (`scripts/keyword_volume.py`로 조회한 수치나 사용자가 준 수치만, 조회일과 함께 쓴다)
- `reference/`의 강의 자료를 규칙처럼 따르기. 계정 다중 운영·계정/채널 매매·저작권 회피·타인 글 복제·정책 우회는 따르지 않고, 수익 수치는 검증되지 않은 주장으로 취급

## 매번 하는 것
- 정책·가격·규제 주제는 **첫 문단에 "20XX년 X월 기준"**
- 참고 자료 링크 2개 이상(실제로 연 URL), 약한 출처는 단독 근거 금지
- 도입 문구·면책 문구·FAQ 개수를 최근 글과 겹치지 않게 변주
- 글을 쓰면 반드시: `python scripts/lint_post.py posts/<파일> --check-variety [--time-sensitive]` → ERROR 0 → `python scripts/build_index.py`
- 넘길 때는 근거 상태(단일 출처, 직접 계산, 일반 상식 문장, 출처 충돌, 날짜 임박)를 숨기지 않고 보고

## 도구 점검 (세션 첫 작업)
웹 검색과 웹 페이지 열기가 되는지 확인한다. 안 되면 정책·가격·제도·의학 글을 쓰지 말고 사용자에게 알린다.
WebFetch가 막혀도 `python scripts/fetch_page.py URL [--grep 키워드]`(curl 기반)로 열리면 그것으로 원문을 확인한다. 둘 다 막히면 클라우드 환경의 Network access 설정(Full 권장)을 사용자에게 요청한다.
네이버 블로그 페이지는 외부에서 열리지 않을 수 있다(차단). 발행된 글의 확인은 사용자가 붙여주는 내용으로 한다.

## 사용자 선호
- 한국어로 답한다. 명확하고 구조적이고 간결하게
- 복잡한 작업은 한 번에 한 단계씩 진행하고, 끝에 다음 단계를 한 줄로 제안
- 읽거나 확인하지 못한 자료는 추정이라고 밝힌다
- 모르는 것은 모른다고 말한다 (지금까지 모든 수정은 사용자가 사실 오류를 짚어서 이뤄졌다)

## 프로젝트 현황 (2026-10-03 기준)
- 블로그: 네이버 `blog.naver.com/hym980610`, 건강·의료·보험 정보 중심. 티스토리는 운영 중단
- 애드포스트 2026-10-02 승인. 일 방문자 약 200명, 평균 체류 약 3분(사용자 제공)
- 방향: 트래픽 기반이 잡혀 고단가(의료·보험 계열) 주제로 점진 이동. 이미 쓴 주제는 제외
- 글 현황: `index/ARTICLES.md` (72편 + 대체 파일 2개), 기준선: `index/LINT_BASELINE.md`
- 별도 사이트 `k-taxcal.co.kr`(계산기)에 계산기를 올리고 네이버에서 소개글로 연결하는 구조가 있음(소개글 2편 작성). 이 저장소의 직접 범위는 아님

## 파일 구조
```
CLAUDE.md                  이 파일
docs/  NAVER_OVERRIDES.md  SOURCE_POLICY.md  WORKFLOW.md  DECISIONS_NEEDED.md
       POST_TEMPLATE_naver.txt  SEO_GUIDELINE_ORIGINAL.md(수정 금지)
       guideline_revision_log.md  course_summary.md
index/ ARTICLES.md(자동)  articles.csv  category_map.csv  BACKLOG.md  LINT_BASELINE.md
scripts/ lint_post.py  build_index.py  common.py  fetch_page.py  keyword_volume.py  source_domains.json
posts/  *_naver.txt
reference/ README.md  course_scripts/(강의 녹취 4개, 참고용)
```
