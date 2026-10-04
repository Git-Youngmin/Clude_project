# 글 1편 작성 절차 (매번 이 순서대로)

규칙 본문은 `NAVER_OVERRIDES.md`(내용·형식)와 `SOURCE_POLICY.md`(출처)에 있다. 이 문서는 순서와 명령어만 다룬다.

## 0. 세션 시작 시 도구 점검 (한 번)
- 웹 검색과 웹 페이지 열기가 되는지 확인한다. WebFetch가 막혀도 `python scripts/fetch_page.py URL`(curl 기반)로 열리면 그것으로 원문을 확인한다
- 둘 다 막히면 정책·가격·제도·의학 글을 쓰지 말고, 클라우드 환경의 Network access 설정(Full 권장)을 사용자에게 요청한다
- 네이버 블로그 페이지는 외부에서 열리지 않을 수 있다. 발행된 글의 확인은 사용자가 붙여주는 내용으로 한다

## 1. 주제 확정
- 중복 확인: `python scripts/find_articles.py 키워드1 키워드2 --recent 5` (띄어쓰기 무시, 표현 변형도 함께 넣는다). 후보는 `index/BACKLOG.md`
- 검색 의도를 한 줄로 정리: 이 키워드를 친 사람은 무엇을 해결하려는가 (원문 §3)
- 검색량·단가: `python scripts/keyword_volume.py 키워드1 키워드2 ... --bid --related 15 --save`. 최근 7일 안에 조회한 키워드는 저장된 값을 써서 API를 부르지 않는다(`--refresh`로 새로 조회). 호출 간격·429 대기·로그는 `scripts/naver_api.py`가 자동 처리(`--status`로 확인). 해석과 축 배분은 `NAVER_OVERRIDES.md` §6. 환경변수가 없으면 사용자가 준 수치만 쓴다
- 날짜가 걸린 주제면 검수 때 `--time-sensitive`를 붙인다

## 2. 조사 (쓰기 전에)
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
- 보고: `NAVER_OVERRIDES.md` §5 형식. 근거가 약한 부분을 숨기지 않는다
- 커밋: 한 글당 한 커밋 `post: {주제} ({파일명})`. 규칙 문서 변경은 별도 커밋 `docs: ...`. `SEO_GUIDELINE_ORIGINAL.md`는 사용자가 지시할 때만 수정
