# 글 1편 작성 절차 (매번 이 순서대로)

규칙 본문은 `NAVER_OVERRIDES.md`(내용·형식)와 `SOURCE_POLICY.md`(출처)에 있다. 이 문서는 순서와 명령어만 다룬다.

## 0. 세션 시작 시 도구 점검 (한 번)
- 웹 검색과 웹 페이지 열기가 되는지 확인한다. WebFetch가 막혀도 `python scripts/fetch_page.py URL`(curl 기반)로 열리면 그것으로 원문을 확인한다
- 둘 다 막히면 정책·가격·제도·의학 글을 쓰지 말고, 클라우드 환경의 Network access 설정(Full 권장)을 사용자에게 요청한다
- 네이버 블로그 페이지는 외부에서 열리지 않을 수 있다. 발행된 글의 확인은 사용자가 붙여주는 내용으로 한다
- API 키 확인: `python scripts/naver_api.py --status` (검색광고 키 3개 `NAVER_AD_*`, API HUB 키 2개 `NAVER_CLIENT_ID`·`NAVER_CLIENT_SECRET`. 없으면 해당 기능만 빼고 진행)

## 주간 루틴 (성장 루프, 주 1회)
1. 사용자가 준 실제 순위(블덱스 블로그 메뉴·직접 검색)를 `index/serp_observations.csv`에 기록. 새 글은 `python scripts/index_check.py --recent 3`으로 API 색인 여부만 참고(미발견이어도 누락으로 단정하지 않음)
2. `python scripts/keyword_research.py --from-ranked`: 실제 순위 20위 안에 든 키워드의 연관어 중 아직 안 쓴 고가치 후보를 분석
3. 결과를 `index/BACKLOG.md`에 반영하고, `NAVER_OVERRIDES.md` §6-2 축 비중을 성과에 맞게 조정 제안
4. 사용자에게 받은 블로그 통계(조회수·유입 검색어)가 있으면 함께 보고에 반영

## 1. 주제 확정
- 중복 확인: `python scripts/find_articles.py 키워드1 키워드2 --recent 5` (띄어쓰기 무시, 표현 변형도 함께 넣는다). 후보는 `index/BACKLOG.md`
- 검색 의도를 한 줄로 정리: 이 키워드를 친 사람은 무엇을 해결하려는가 (원문 §3)
- 후보 분석: `python scripts/keyword_research.py 후보1 후보2 ... [--expand 15] [--ages 40]` → 검색량·입찰가·가치·문서수·포화도·최근 7일 발행·내 순위·추세·성수기·기회지수를 한 표로 본다. 검색량·단가만 필요하면 `keyword_volume.py --bid`. 캐시(검색량 7일, 종합 분석 당일)와 호출 간격·429 대기·로그는 자동(`naver_api.py --status`). 해석과 축 배분은 `NAVER_OVERRIDES.md` §6. 키가 없으면 사용자가 준 수치만 쓴다
- 최종 후보는 사용자에게 블덱스 키워드 분석 조회를 요청하고, 제목 표현의 검색량을 확인한다(기준: `NAVER_OVERRIDES.md` §6-1 주제 확정 3단계)
- 날짜가 걸린 주제면 검수 때 `--time-sensitive`를 붙인다

## 2. 조사 (쓰기 전에)
- 독자 질문: `python scripts/questions.py "키워드"` → 지식iN·카페 최신 질문 20개(약 500토큰). FAQ·소제목의 **주제**만 참고하고, 문장 복사·근거 사용 금지. 병원명이 나온 질문은 쓰지 않는다
- 검색 쿼리는 짧고 구체적으로, 서로 다른 각도로 여러 번. 핵심 사실은 원문 페이지를 연다
- 페이지 열기: `python scripts/fetch_page.py URL [--grep 키워드] [--after 문구]`. 범위를 좁혀 필요한 부분만 본다(기본 4000자, 메뉴 자동 제거, `--full`은 전체)
- 도구는 사이트의 robots.txt를 먼저 확인하고, 자동 접근이 막힌 곳(예: 건보공단 `/nhis/` 경로, 네이버 블로그)은 열지 않는다. 그때는 같은 내용의 다른 공식 출처(복지부 보도자료·고시 PDF·정책브리핑)를 쓰거나 사용자에게 화면 내용을 요청한다. 링크로 주소를 거는 것은 문제없다
- 첨부 PDF(고시·보도자료)는 robots.txt가 허용하는 사이트에서만 내려받아 `pdftotext -layout`으로 텍스트를 뽑은 뒤 `grep`으로 필요한 줄만 본다
- 출처 등급과 충돌 처리는 `SOURCE_POLICY.md`. 의료·금융은 "틀리면 독자가 손해 보는 정보"부터 가장 강한 출처로 확인한다
- 조사 후 "근거 상태 메모"를 대화에 남긴다 (보고에 쓴다)

## 3. 작성
- `docs/POST_TEMPLATE_naver.txt` 뼈대에 `NAVER_OVERRIDES.md` 규칙을 적용한다. 도입·FAQ 개수·면책 문장은 `find_articles.py --recent 5` 결과와 겹치지 않게

## 4. 검수 (필수)
```
python scripts/lint_post.py posts/파일명_naver.txt --check-variety [--time-sensitive] [--no-refs]
```
- ERROR는 모두 고친다. WARN은 하나씩 읽고 타당한 이유가 있으면 두되, 보고에 적는다
- INFO "내부 참조 확인 필요"는 `find_articles.py`로 그 글이 실제로 있는지 확인한다
- 미분류 도메인이 나오면 등급을 정해 `scripts/source_domains.json`에 등록한다
- 검수 도구가 못 보는 것(직접 확인): 참고 링크를 실제로 열었는가, 약한 출처를 단독 근거로 쓰지 않았는가, 경험·후기를 지어내지 않았는가, 가입·해지·복용 중단을 권유하지 않았는가

## 5. 인덱스 갱신
```
python scripts/build_index.py
```
- 새 글의 분류는 `index/category_map.csv`에 `파일명,분류,시리즈,` 한 줄을 추가하고 다시 실행한다
- 함께 보면 좋은 글은 사용자가 발행 때 직접 넣는다. 보고에 추천 목록을 줄 때만 `python scripts/related_links.py posts/파일명_naver.txt`
- 사용자가 발행 주소를 알려주면: `python scripts/sync_published.py --add URL "발행 제목"` → `python scripts/build_index.py` (여러 편이면 목록을 파일로 받아 `--import`). 네이버에는 접속하지 않는다
- 쓴 주제는 `index/BACKLOG.md`에서 지운다

## 6. 보고와 커밋
- 세션을 마치기 전 `docs/NEXT_STEPS.md`를 갱신한다(지금 상태, 다음 할 일, 사용자에게 받을 것)
- 보고: `NAVER_OVERRIDES.md` §5 형식. 근거가 약한 부분을 숨기지 않는다
- 커밋: 한 글당 한 커밋 `post: {주제} ({파일명})`. 규칙 문서 변경은 별도 커밋 `docs: ...`. `SEO_GUIDELINE_ORIGINAL.md`는 사용자가 지시할 때만 수정

## 후보 표 표기 규칙 (2026-10-07 사용자 요청, 같은 날 개정)
- 후보 표를 보여 달라고 하면 **기회점수와 월 발행**을 항상 같이 보여준다(황금점수는 표에서 뺐다. csv에는 남아 있고 `calibrate.py`가 참고로 비교한다)
- **기회점수** = 가치지수(검색량×입찰가÷100만) ÷ √포화도. 이 도구가 만든 자체 점수이고 블덱스·마피아넷 지표가 아니다. 포화도는 API 누적 문서수 기반이라 부정확하다는 한계가 있다
- '경쟁 구간(저/중/고)'은 검색량만으로 나눈 **필요 블로그 수준 추정**이며 경쟁률이 아니다. 표에 그렇게 밝힌다
- 이 점수들은 아직 검증되지 않았다. 아래 보정 루프로 실제 조회수와 맞춰 본다

## 지표 보정 루프 (2026-10-07 사용자와 합의한 전략)
1. 글을 쓰기 **전에** 키워드 지표(검색량·입찰가·월 발행·기회점수·의도·시즌)를 `index/calibration.csv`에 기록한다. 발행 후 값은 오염되므로 쓰지 않는다
2. 사용자가 주는 조회수 순위 화면은 `index/views_snapshots.csv`에 쌓는다. 같은 시각(가능하면 자정 직후)에 받으면 날짜 비교가 정확하다
3. `python scripts/calibrate.py`로 지표와 조회수의 순위상관을 본다. 글이 20편 이상 쌓이면 후보 선정 규칙(경쟁 구간·정렬 기준)을 데이터에 맞게 고친다
4. 의도(비용·증상·정보)별, 발행 후 경과일별로도 나눠 본다
- 첫 결과(7편, 2026-10-06): 기회점수·황금점수 모두 조회수와 맞지 않았다(기회 -0.59, 황금 -0.85). 비용형·공식 근거 글이 강한 경향은 있으나 표본 부족. 발행 경과일 차이도 섞여 있다
