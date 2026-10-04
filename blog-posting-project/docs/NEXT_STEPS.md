# 다음 세션 인계 메모 (마지막 갱신 2026-10-04)

새 세션은 이전 대화를 기억하지 못한다. 진행 상황과 남은 일만 여기에 적는다. 규칙은 다른 문서에 있다.

## 지금 상태
- 2026-10-04 세션에서 저장소 정리·도구·전략을 갖춤 (브랜치 `claude/sharp-franklin-vyrwbi`)
- 검색광고 API(`NAVER_AD_*`): 실호출 정상 확인
- NAVER API HUB(`NAVER_CLIENT_ID`, `NAVER_CLIENT_SECRET`): 사용자가 환경변수 저장함. **실호출 미확인**
  (코드는 공식 명세 기준으로 작성, 가짜 응답으로 로직 시험, 실제 주소는 401 응답으로 확인)
- 예시 글 1편 작성(`national_health_checkup_2026_naver.txt`, 미발행)

## 다음 세션에서 할 일 (순서대로)
1. `python scripts/naver_api.py --status`로 API HUB 키가 들어왔는지 확인. 없으면 변수 이름·환경을 사용자에게 확인 요청
2. API HUB 실호출 시험 (호출 수 최소로)
   - `python scripts/rank_check.py 비문증` → 블로그 검색 동작 확인
   - `python scripts/keyword_research.py 녹내장` → 블로그 검색 + 검색어 트렌드 동작 확인
   - 오류가 나면 응답을 보고 `scripts/naver_api.py`의 `hub_request`를 고친다(401이면 앱의 API 권한 확인)
   - **"Connection reset by peer"(연결 끊김)가 나면**: 2026-10-04 두 번째 세션에서 한 번 발생. 같은 시각 다른 세션에서는
     같은 주소가 curl·파이썬 모두 정상(401)이었고, 국내 공공 사이트에서도 같은 끊김이 간헐적으로 있었다 → 일시적일 가능성이 큼.
     이제 스크립트가 3초·8초 간격으로 최대 3번 자동 재시도한다. 그래도 실패하면 아래로 진단한다
     `curl -sS -o /dev/null -w "%{http_code}\n" "https://naverapihub.apigw.ntruss.com/search/v1/blog?query=test"`
     → 401이면 네트워크는 정상(잠시 뒤 다시 실행), 000이나 연결 오류가 계속되면 사용자에게 Network access 설정 확인 요청
3. 정상이면 `python scripts/rank_check.py --published`로 첫 순위 기록(약 140회 호출, 하루 한도 25,000회)
4. 1순위 후보 종합 분석: `python scripts/keyword_research.py 비문증 녹내장 백내장수술비용 라식라섹차이 치매검사 --expand 10`
5. 결과로 백로그를 갱신하고 첫 글 주제를 사용자에게 제안 → 승인되면 `WORKFLOW.md` 순서로 작성

## 사용자에게 받을 것 (있으면 반영)
- 블로그 통계: 조회수 상위 글, 유입 검색어 (순위 추적·확장의 근거)
- 네이버 블로그 운영정책 화면 (제재 기준 근거. `NAVER_OVERRIDES.md` §6-4는 아직 보수적 추정)
- 발행할 때마다 주소와 발행 제목 → `sync_published.py --add`

## 참고
- 모델: 일반 글은 Sonnet(높음), 판단이 어려운 YMYL 주제·전략·도구 작업은 Opus (사용자 안내 내용, 정해진 규칙 아님)
- 사용량을 재려면 글 한 편 전후로 `/usage` 비교를 권했다
