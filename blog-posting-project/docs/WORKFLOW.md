# 글 1편 작성 절차 (매번 이 순서대로)

## 0. 세션 시작 시 (한 번)
1. `CLAUDE.md` → `docs/NAVER_OVERRIDES.md` → `docs/SOURCE_POLICY.md`를 읽는다
2. **`docs/SEO_GUIDELINE_ORIGINAL.md`를 실제로 연다.** 최소한 §6 §7 §9 §10 §14 §15 §16 §22 §23 §24 §26 §31. 요약이나 기억에 의존하지 않는다
3. **도구 점검**: 웹 검색과 웹 페이지 열기가 되는지 첫 작업으로 확인한다. 안 되면 정책·가격·제도·의학 글을 쓰지 말고 사용자에게 보고한다
4. `index/ARTICLES.md`를 읽어 이미 쓴 글과 시리즈를 파악한다

## 1. 주제 확정
- 중복·유사 글이 있는지 `index/ARTICLES.md`와 `index/BACKLOG.md`를 확인한다
- 검색 의도를 한 줄로 정리: 이 키워드를 친 사람은 무엇을 해결하려는가 (원문 §3)
- 후보 키워드와 표현 변형을 `python scripts/keyword_volume.py 키워드1 키워드2 ... --related 20 --save`로 조회한다(최대 5개씩). 해석 규칙은 `NAVER_OVERRIDES.md` §6. 환경변수가 없으면 사용자가 준 수치만 쓴다
- 날짜가 걸린 주제면 `--time-sensitive`로 검수할 글로 표시한다

## 2. 조사 (쓰기 전에)
- 검색 쿼리는 짧고 구체적으로, 서로 다른 각도로 여러 번. 핵심 사실은 원문 페이지를 연다 (WebFetch가 막히면 `python scripts/fetch_page.py URL --grep 키워드`)
- 출처 등급(`SOURCE_POLICY.md`)을 매기고, 충돌하는 내용은 정리해둔다
- 의료·금융 주제는 "독자가 틀리면 손해 보는 정보"를 먼저 골라 가장 강한 출처로 확인한다
- 조사 후 "근거 상태 메모"를 머릿속이 아니라 대화에 남긴다 (나중에 보고에 쓴다)

## 3. 작성
- `docs/POST_TEMPLATE_naver.txt` 구조. 도입은 최근 5편과 겹치지 않게 변주
- 각 H2는 검색자가 치는 질문이나 상황 표현으로. 각 H3의 첫 문장은 직접 답
- FAQ는 **본문 재서술이 아니라 다음 궁금증**. 개수는 2~4개로 변주
- 첫 문단에 날짜 스탬프(시점 의존 주제), 정의문이나 직접 답
- 면책 문단은 주제에 맞게 다른 문장으로

## 4. 검수 (필수)
```
python scripts/lint_post.py posts/파일명_naver.txt --check-variety [--time-sensitive] [--no-refs]
```
- ERROR는 모두 고친다. WARN은 하나씩 읽고 타당한 이유가 있으면 두되, 보고에 적는다
- INFO의 "내부 참조 확인 필요"는 `index/ARTICLES.md`에서 그 글이 실제로 있는지 직접 확인한다
- 미분류 도메인이 나오면 등급을 정해 `source_domains.json`에 등록한다

## 5. 인덱스 갱신
```
python scripts/build_index.py
```
- 새 글의 `category`, `series`를 `index/articles.csv`에서 채운다(비어 있으면 `category_map.csv`에 추가 후 다시 실행)
- 사용자가 발행했다고 알려주면 `status=published`, `published_url`을 기록한다

## 6. 사용자에게 보고
`NAVER_OVERRIDES.md` §5 형식. 근거가 약한 부분을 숨기지 않는다.

## 7. 커밋
- 한 글당 한 커밋: `post: {주제} ({파일명})`
- 규칙 문서를 바꿀 때는 별도 커밋: `docs: ...` (원문 가이드라인 `SEO_GUIDELINE_ORIGINAL.md`는 사용자가 지시할 때만 수정)

## 자주 하는 실수 점검표
- [ ] 같은 도입 문구를 또 썼는가
- [ ] FAQ가 본문을 요약한 것은 아닌가, 개수가 또 3개인가
- [ ] 날짜가 본문 첫 문단에 있는가
- [ ] 참고 링크는 실제로 열어본 것인가, 약한 출처를 단독 근거로 쓰지 않았는가
- [ ] 존재하지 않는 글을 "앞서 정리한 글"이라고 하지 않았는가
- [ ] 써보지 않은 제품·가보지 않은 장소를 경험한 것처럼 쓰지 않았는가
- [ ] 가입·해지·복용 중단을 권유하는 문장이 없는가
