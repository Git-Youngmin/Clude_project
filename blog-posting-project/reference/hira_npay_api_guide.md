# 심평원 비급여진료비정보서비스 OpenAPI 활용 요약 (공공데이터포털, 사용자 제공 docx 2종 = 동일 파일, 2019-09 개정판)
원문: `reference/hira_npay_openapi_guide_2019.docx` (원본 통째 보관), 검색용 텍스트 `reference/hira_npay_openapi_guide_2019.txt`

용도: 비급여 비용 글(모발이식·충치·라식 등)의 수치를 사용자 캡처 대신 API로 받는다. 병원명은 집계에만 쓰고 글에는 쓰지 않는다.
키: 환경변수 `DATA_GO_KR_KEY`로만 읽는다. 채팅·저장소에 키를 쓰지 않는다(`.env`도 커밋 금지).

## 서비스 공통
- 서비스 ID SC-OA-08-06 / NonPaymentDamtInfoService
- URL: `apis.data.go.kr/B551182/nonPaymentDamtInfoService/<오퍼레이션>` (문서는 http, 실제 접속은 https 우선 시도)
- REST GET, XML 응답, 인증은 `ServiceKey`(필수), 공통 `pageNo`, `numOfRows`(옵션)
- 호출 제한(문서): 오퍼레이션당 **30 tps**, 평균 응답 500ms, 최대 메시지 4000bytes(양식 문구, 실제 응답은 더 클 수 있음)
- 일일 호출 한도: 문서에 없음 -> 공공데이터포털 마이페이지 활용신청 상세에서 확인(미확인)
- 데이터 갱신: **월 1회** -> 같은 항목을 한 달 안에 재호출하지 않는다

## 오퍼레이션
1. `getNonPaymentItemCodeList2` (16.3월 이후 항목코드): 항목 분류(divCd1~3)와 코드. 이름으로 `npayCd` 찾기에 사용
2. `getNonPaymentItemClcdList` (종별 통계): 코드(`npayCd`, `npayKorNm`)별로 **전체·상급종합·종합병원·치과병원·한방병원·병원·요양병원**의 최소(prcMin*)·최대(prcMax*)·평균(prcAvg*)·중간(middAvg*) 비용, `stdDate`. 값 0은 해당 종별 자료 없음. 예: `모발이식술료/모발이식술/2,000모이상` 전체 평균 7,250,000(문서 예시값). **최빈값은 없다**
3. `getNonPaymentItemHospList2` (항목별 병원 목록 요약): 필수 `itemCd`; 옵션 `clCd`(""전체/01상급종합/11종합병원/41치과병원), `sidoCd`, `sgguCd`, `yadmNm`, `searchWrd`. 응답 `ykiho`(암호화 요양기호), `yadmNm`, 시도·시군구, `npayCd`, `npayKorNm`, `minPrc`, `maxPrc`, `adtFrDd`, `adtEndDd`
4. `getNonPaymentItemHospDtlList` (병원 상세): 필수 `ykiho`(2번/3번 응답값을 그대로 사용, 가공 금지); 병원의 전체 비급여 항목별 `curAmt`
5. `getNonPaymentItemSidoCdList` (지역별 정보): **명세 미확인.** 키가 생긴 뒤 실제 응답으로 확인
- 1번의 구버전(`...CodeList`, `...HospList`)은 16.2월 이전 자료라 쓰지 않는다

## 이 프로젝트의 사용 규칙
- 수치 글 흐름: CodeList2로 `npayCd` 확인 -> ClcdList로 전국·종별 평균/중간 -> 필요하면 HospList2로 시도·시군구별 병원 가격을 모아 지역 평균·최빈 직접 계산
- 호출은 `scripts/datagokr_api.py`로만 한다(간격 0.3초, 서비스당 하루 1,000회 자체 상한, 일별 합계 `index/api_usage.csv`). 규칙 본문은 `docs/WORKFLOW.md` 0단계
- 받은 원자료는 `reference/hira_npay_api_<항목>_<날짜>.md`(또는 csv)로 저장하고 글의 근거로 삼는다. 월 1회 갱신이므로 같은 달에는 캐시를 쓴다
- 검증: 처음 쓸 때는 기존 캡처 자료(`hira_npay_hair_transplant_2026-10-07.md`, `..._cavity_...`, `..._lasik_map_...`)와 수치를 대조한다. 일치하지 않으면 API 값을 쓰지 않고 이유를 먼저 밝힌다
- 글에서는 병원 이름·URL을 쓰지 않는다. 출처 표기는 "건강보험심사평가원 비급여 진료비용 정보(공공데이터포털 OpenAPI)" + 조회일

## 2026-10-08 실호출 시험으로 확인된 것 (상세: `hira_npay_api_test_2026-10-08.md`)
- 키는 Encoding 키라 URL에 그대로 붙인다(추가 인코딩 금지). `_type=json` 가능
- `ClcdList`·`SidoCdList`는 항목 필터 없이 전체 711건을 페이지로 받아 로컬에서 거른다(명세 5번 "미확인" 해소: 시도별 최대·최소·평균·중간 17개 시도 필드)
- 병원 목록은 병원급 이상만(의원 0건). 라식·라섹·충치·모발이식 수치가 웹 캡처와 일치하지 않아 **글의 근거로는 아직 쓰지 않는다**
