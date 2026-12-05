# draft 인계 구조 (글 작성 → 사진 추가 → 네이버 임시저장)

사용자 결정(2026-11-02): 글은 Claude가 쓰고, 사진 추가와 네이버 **임시저장까지만** 사용자 PC의 Codex가 한다. 발행은 사용자가 직접 누른다.
이 문서가 이 구조의 규칙 한 곳이다(다른 문서에는 위치만 적는다). 글 내용·출처·형식 규칙은 `NAVER_OVERRIDES.md`·`SOURCE_POLICY.md`가 그대로 적용된다.

## 1. 흐름과 상태값
| 단계 | 담당 | 결과 | `status.json`의 state |
|---|---|---|---|
| 주제 선택 | 사용자 | 후보 중 하나 | (없음) |
| 글 작성·검수 | Claude | `posts/<파일>_naver.txt`, `lint_post.py` 통과 | (없음) |
| 꾸러미 생성 | Claude | `python scripts/make_draft_package.py posts/<파일>` → `drafts/<slug>/` | `ready_for_codex` |
| 사진 만들기·넣기, 임시저장 | Codex(사용자 PC) | PC의 `images/`(git에는 안 올림), 네이버 임시저장 글 | `images_done` → `draft_saved` |
| 최종 확인·발행 | 사용자 | 발행 | `published` |
| 주소 등록·추적 | Claude | `find_published.py`, 3일·7일 조회수 | `tracked` |

- Codex를 1시간 간격으로 돌릴 때의 점검 지시는 `drafts/CODEX_SCHEDULE.md`(대기 글이 없으면 아무것도 바꾸지 않고 끝낸다)
- 막혔을 때 Codex는 state를 `blocked`로 두고 `status.json`의 `codex.notes`에 이유를 적고 멈춘다(자동으로 다시 시도하지 않는다)
- 사용자가 "발행했다"고 알리면 Claude가 `status.json`을 `published`로 바꾸고 `queue.csv`를 갱신한 뒤 `ROUTINES.md` R5(주소 등록)를 한다

## 2. 폴더와 파일
```
drafts/
  README.md        위치 안내만
  CODEX_TASK.md    Codex에게 주는 작업 지시(프롬프트 원문)
  queue.csv        slug, keyword, state, owner, updated, source_post (대기열)
  <slug>/
    title.txt      올릴 제목
    body.txt       본문(소제목 기호 없음, 빈 줄로 구분. 제목 후보·태그 제외)
    tags.txt       태그 5개 한 줄
    meta.json      제목 후보, 소제목 목록(level 2·3, kind), 내부 링크, 참고 자료, 원본 파일
    image_brief.md 사진 개수·위치·스타일·금지 사항
    images/        Codex가 만든 사진(PC에만 둠, git에 올리지 않음. PROMPTS.md만 올림)
    status.json    진행 상태와 단계별 기록
```
- `title.txt`·`body.txt`·`tags.txt`·`meta.json`·`image_brief.md`는 **자동 생성물**이다. 글을 고치려면 `posts/` 파일을 고치고 같은 명령을 `--force`로 다시 돌린다(`images/`는 그대로 두고 status는 `ready_for_codex`로 돌아간다)
- 쓰는 사람을 나눠서 충돌을 막는다: Claude는 위 5개 파일과 `queue.csv`의 `ready_for_codex` 행, Codex는 `images/`와 `status.json`의 `codex` 칸·state·history만 쓴다. 둘 다 작업 전에 `git pull --rebase`, 끝나면 커밋·푸시한다(`main` 하나, PR 없음)

## 3. Codex의 범위(사용자 지시)
- **한다**: `images/`에 사진을 만들어 두고, 네이버 글쓰기 화면에서 `title.txt`·`body.txt`로 글을 채우고 `image_brief.md` 위치에 사진을 넣어 **임시저장**한다
- **하지 않는다**: 최종 발행 확인 버튼 누르기(예약 발행 포함. 태그 입력을 위해 '발행' 버튼으로 설정 창을 여는 것만 허용, 아래 4번), 본문·제목·태그 문장 고치기, 로그인 정보 입력 대행, 캡차·2차 인증 우회, 다른 글 건드리기
- 로그인은 사용자 PC 브라우저에 이미 되어 있는 상태를 쓴다. 로그인 정보·쿠키·API 키는 저장소와 채팅에 남기지 않는다
- 로그인 화면·캡차·2차 인증·예상 밖 화면이 나오면 멈추고 state를 `blocked`로 한다. 단 '작성 중인 글 복구' 확인창은 예외로, 취소하고 진행하며 `codex.notes`에 기록한다(사용자 결정 2026-11-02, 상세는 `drafts/CODEX_TASK.md`)
- 네이버가 자동화를 제한할 수 있고 네이버의 자동 입력·AI 생성 이미지 관련 운영정책은 확인하지 못했다(`NAVER_OVERRIDES.md` §6-3). 그래서 임시저장까지만 자동으로 하고 발행은 사람이 한다. 같은 날 여러 편을 몰아 저장하지 않는다

## 4. 사진 규칙
- 이미지 총 5장: 별도 표지 없이 증상·원인·구분·치료·FAQ 등 주제 구간의 설명이 모두 끝난 뒤에 분산한다. 첫 본문 이미지를 대표로 지정한다. 구간이 부족하면 관련성이 높은 위치를 수동 지정한다.
- 기존 발행 글처럼 흰색·하늘색 바탕, 남색 제목과 청록 번호 상자, 세로로 긴 이미지에 큰 신체 그림, 3~4개 번호별 설명 상자, 여러 핵심 단서와 작은 삽화을 사용한다. 본문과 근거에서 확인된 설명·수치만 넣고 오탈자와 의미를 검수한다.
- 금지: 실제 사람 얼굴, 실제 병원·브랜드·제품 로고, 확인되지 않은 주장·수치, 가짜 차트·전후 비교, 자극적인 부위 묘사
- 대체 텍스트는 `image_brief.md`의 제안을 쓴다
- 관련 글 2개는 기존 발행 글처럼 제목·썸네일·요약이 보이는 미리보기 카드만 세로로 배치하고 중복 제목·URL은 빼며,, 참고 자료 URL은 원문 그대로 유지한다.
- 네이버 임시저장본의 이미지와 위치를 확인한 뒤에는 로컬 PNG 파일을 삭제해 용량을 관리할 수 있다. 프롬프트와 상태 기록은 남긴다. Git에 이미 올라간 이미지 이력은 그대로 남는다.

## 5. 완료 기준(Codex가 `draft_saved`로 바꾸기 전)
1. 네이버 임시저장 글의 제목이 `title.txt`와 같다
2. 본문 문장이 `body.txt`와 같다(줄바꿈과 소제목 서식 외 변경 없음)
3. 사진이 `image_brief.md`의 위치에 들어가 있다
4. 태그는 Codex가 발행 설정 창에서 `tags.txt`대로 넣고(발행 확정은 누르지 않고 창만 닫는다), 임시저장 뒤 다시 열어 유지되는지 확인해 `codex.tags_entered`를 true/false로 적는다(상세는 `drafts/CODEX_TASK.md`, 사용자 결정 2026-12-02)
5. `status.json`에 임시저장 시각을 적고 커밋·푸시했다(사진 파일은 git에 올리지 않는다, 파일 이름·sha256은 `codex.images`에 기록)
