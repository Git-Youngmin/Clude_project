# index/ 데이터 사전 (2026-10-10)

`index/` 안 파일이 무엇이고, 누가 갱신하고, 어느 스크립트가 읽는지 한눈에 보는 표다. 파일을 옮기거나 열 이름을 바꾸기 전에 이 표의 "읽는 스크립트"를 먼저 확인한다. 문자 인코딩은 UTF-8(BOM 있음), 파일명은 NFC로 비교한다(`common.file_key`).

## 1. 글 목록 (핵심, 자동 생성·수동 연결 혼합)
| 파일 | 내용 | 갱신 | 읽는 스크립트 |
|---|---|---|---|
| `articles.csv` | 저장소 글 95개의 제목·분류·글자수·FAQ 수·상태(status)·발행 주소(published_url) | `build_index.py`가 `posts/`에서 재생성, 상태·주소는 `sync_published.py` 또는 수동 | find_articles, related_links, lint_post, keyword_research, sync_published |
| `ARTICLES.md` | 위 목록의 사람이 읽는 판(자동 생성, 직접 수정 금지) | `build_index.py` | (사람) |
| `published.csv` | 실제 발행된 글(88편)의 주소·제목·발행일·**발행 시각(time)**·저장소 파일 연결(file, match) | `sync_published.py --import`(RSS) 또는 `--add`, `find_published.py`(검색 API, match 열 `api`, 시각 비움) | related_links, find_articles, index_check, lint_post, score_v2, keyword_research |
| `category_map.csv` | 파일→분류·시리즈 | 글을 쓸 때 한 줄 추가(수동) | build_index, score_v2(분류 계수) |
| `BACKLOG.md` | **현재 후보 10**·작성함·예비·제외·시즌 | R1 때 교체(수동) | (사람) |
| `LINT_BASELINE.md` | 기존 글 검수 기준선(2026-10-04) | 수동 | (사람) |

## 2. 키워드·후보 조사
| 파일 | 내용 | 갱신 | 읽는 스크립트 |
|---|---|---|---|
| `keyword_volume.csv` | 키워드별 검색량(PC·모바일)·입찰가·경쟁도 조회 기록(날짜별) | `keyword_volume.py`·`keyword_research.py` | keyword_research |
| `keyword_research.csv` | 키워드 종합 분석(검색량·입찰가·포화도·월발행·추세·성수기·의도·시즌·뉴스 7일) 날짜별 기록 | `keyword_research.py` | score_v2(최신 행) |
| `serp_observations.csv` | 사용자가 준 실제 검색 순위 관찰 | 수동 | index_check, keyword_research |
| `index_check.csv` | API 색인 여부 참고 기록 | `index_check.py` | index_check |
| `score_params.json`, `score_overrides.json` | 점수 가중치·후보별 보정·분류(click_group) | 수동(규칙 변경은 TOPIC_SCORING 기록) | score_v2 |

## 3. 측정 데이터 (사용자가 주는 화면을 옮겨 적음)
| 파일 | 내용 | 열 의미 | 읽는 스크립트 |
|---|---|---|---|
| `views_snapshots.csv` | 조회수 순위 화면 | date, time(`최종`=그날 마감), rank, 제목 앞부분, 조회수, 메모(일 총 조회수 등) | calibrate, score_v2 |
| `views_cumulative.csv` | 글 목록 누적 조회수 스냅샷 | snapshot, 제목, 누적 조회수 | (수동 분석) |
| `views_weekly.csv` | 순위 화면 '주간' 조회수(상위 40, 사용자 요청 2026-10-26: 일간 대신 주간으로 받음) | period, captured, rank, title_head, views, note | (수동 분석, 일평균은 ÷7로 계산) |
| `views_monthly.csv` | 월간 순위(2026-09, 59편) | rank, 제목, file, 월 조회수, 일평균 | related_links(내부 링크 예외) |
| `adpost_daily.csv` | 애드포스트 일별 노출·클릭·수익 | date, impressions, clicks, revenue | score_v2(클릭 항 K) |
| `adpost_content.csv` | 수익 기여 콘텐츠(노출 기여도 막대 눈대중, 클릭 기여는 정확) | kind(노출/클릭), rank, file | score_v2(클릭 항 K) |
| `inflow.csv` | 유입 채널·검색어(블로그 전체는 file 열이 비어 있고, 글별 지표는 file이 채워져 분모가 그 글 방문수) | level(채널/검색어), 비중(%), 추정 방문, file(연결), note(분모) | (수동 분석) |
| `visit_hours.csv` | 시간대별 방문 비중(막대 눈대중) | hour 0~23, share_pct | (수동 분석) |
| `ai_citations.csv` | 블로그 프로필의 AI 브리핑 인용수(누적·월별, 본인만 보임) | snapshot, cumulative, month, month_citations, basis_month, basis_citations | (수동 분석) |
| `archive/publish_time_test.csv` | 발행 시각 짝 실험 기록(보류) | pair, arm, planned_time | (수동 분석) |
| `calendar_flags.csv` | 달력 태그(2026-09-01~10-31): 요일, 평일·주말·공휴일, 연휴 묶음(몇 번째 날), 확인 정도. 대체공휴일은 추정이라 확인 필요 | date, weekday, day_type, holiday_block, note, confidence | (수동 분석: 일별 조회수·유입·애드포스트를 요일·연휴로 나눠 볼 때) |
| `avg_dwell.csv` | 일별 평균 사용시간(초): 전체·피이웃·서로이웃·기타(통계 > 방문분석) | date, weekday, total_s, follower_s, mutual_s, other_s | (수동 분석) |
| `weekly_report.csv` | 네이버 주간 리포트(조회수 순위 10·유입 검색어 순위 10). 검색어 증감은 직전 주 대비(추정) | period_start, period_end, table, rank, item, value, delta_vs_prev, file | (수동 분석) |

## 4. 점수 보정·점검 결과 (분석 산출물)
| 파일 | 내용 | 갱신 | 읽는 스크립트 |
|---|---|---|---|
| `calibration.csv` | **글을 쓰기 전** 기록한 키워드 지표(발행 후 값 금지) | 글 쓸 때 한 줄 추가 | calibrate, score_v2 |
| `calibration_log.csv` | 스냅샷별 지표-조회수 순위상관 로그 | `score_v2.py --log` | (사람) |
| `archive/calibration_retro.csv` | 소급 점검 1차(10월 발행 15편) | 1회성 | (수동 분석) |
| `calibration_retro2.csv` | 소급 점검 2차(9월 발행 43편, 분류 계수의 근거) | 1회성 | score_v2(분류 계수 C) |
| `api_usage.csv` | API 호출 일별 합계(세션 간 공유) | `datagokr_api.py`, `naver_api.py` 자동 | api_usage, datagokr_api, naver_api, hira_npay |

## 5. 주의
- **`score_v2.py`는 `calibration_retro2.csv`(열 이름이 한글)와 `category_map.csv`, `adpost_content.csv`, `published.csv`를 읽는다.** 열 이름이나 파일 위치를 바꾸면 점수가 조용히 틀어질 수 있으니, 바꾼 뒤 `python scripts/score_v2.py 치아미백비용`으로 출력 확인
- `api_usage.csv`·`keyword_*.csv`는 호출할 때마다 바뀌므로 바뀐 턴에 커밋한다
- 같은 글을 가리키는 열은 대부분 `file`(영문 파일명)이다. 파일명을 바꿀 때는 `articles.csv`·`category_map.csv`·`published.csv`·`adpost_content.csv`·`views_monthly.csv`·`inflow.csv`·`archive/publish_time_test.csv`·`calibration_retro2.csv`를 함께 고친다
- 분석 결과의 해석은 `docs/ANALYSIS_LOG.md`, 종합은 `docs/STATUS_REPORT_2026-10-10.md`
