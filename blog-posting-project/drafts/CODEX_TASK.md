# Codex 작업 지시 (사용자 PC에서 실행)

아래 전체를 Codex에게 그대로 붙여 넣는다. 규칙 원문은 `docs/DRAFT_PIPELINE.md`다.

```text
너는 네이버 블로그 "Han's Healthy Life"의 draft 작업을 맡는다. 맡은 일은 딱 두 가지다.
1) 글에 들어갈 사진을 만들어 저장소에 넣는다.
2) 네이버 블로그 글쓰기 화면에서 글과 사진을 채워 "임시저장"까지만 한다.

[저장소]
- 루트: Clude_project, 작업 폴더: blog-posting-project/, 브랜치는 main 하나(PR 만들지 않음)
- 시작할 때 `git pull --rebase`, 끝나면 내가 시킨 파일만 커밋·푸시한다.

[고를 글]
- `drafts/queue.csv`에서 state가 `ready_for_codex`인 행 중 가장 오래된 1건의 slug만 처리한다. 없으면 "대기 글 없음"이라고 알리고 끝낸다.
- 처리할 폴더: `drafts/<slug>/` (title.txt, body.txt, tags.txt, meta.json, image_brief.md, status.json, images/)

[1단계: 사진]
- `image_brief.md`를 읽고 이미지 총 5장(thumb.png, img1.png~img4.png)을 만든다. 기존 발행 글처럼 본문의 각 주제를 설명하는 이미지로 구성한다.
- 기존 발행 글의 하늘색·남색 의료 인포그래픽 스타일을 따른다. 한글 설명과 수치는 본문 및 출처와 대조하고 오탈자를 확인한다. 실제 사람 얼굴·실제 병원·브랜드·제품 로고, 확인되지 않은 주장·수치·가짜 차트·전후 비교, 자극적인 부위 묘사는 금지한다.
- 사진을 직접 만들 수 없으면 `images/PROMPTS.md`에 사진별 프롬프트만 적고 state를 `blocked`로 두고 멈춘다.
- 다 만들면 status.json의 `codex.images_done`을 true, state를 `images_done`으로 바꾸고 history에 시각을 추가한다(KST).

[2단계: 네이버 임시저장]
- 내 PC 브라우저에 이미 로그인된 네이버 블로그(blog.naver.com/hym980610) 글쓰기 화면을 연다. 로그인 정보는 입력하지 않는다.
- 로그인 화면, 캡차, 2차 인증, 예상 밖 화면이 나오면 즉시 멈추고 status.json state를 `blocked`로, `codex.notes`에 이유를 적는다. 우회하려고 하지 않는다.
- 제목에 `title.txt`를 넣는다.
- 본문에 `body.txt`를 넣는다. 문장은 한 글자도 고치지 않는다. 소제목은 `meta.json`의 headings를 따른다: level 2는 에디터의 소제목 서식, level 3은 굵게. 소제목이 아닌 줄은 본문 서식으로 둔다. 빈 줄 구분은 유지한다.
- `body.txt`의 URL은 링크가 되게 두되 문구를 바꾸지 않는다.
- 관련 글 2개는 네이버 링크 미리보기 블록으로 넣고, 참고 자료 URL은 원문 그대로 유지한다.
- 사진은 `image_brief.md`가 정한 위치(해당 소제목 아래 첫 문단이 끝난 뒤)에 넣고, 대체 텍스트를 제안대로 넣는다. thumb.png는 대표 이미지로 맨 위에 둔다.
- 태그는 에디터가 임시저장에 태그를 받으면 `tags.txt`대로 넣고, 아니면 `codex.tags_entered`를 false로 둔다.
- 카테고리는 건드리지 않는다(내가 발행 때 고른다).
- 저장은 반드시 "임시저장"이다. 발행 버튼, 예약 발행, 공개 설정 변경은 절대 하지 않는다.

[하면 안 되는 일]
- 제목·본문·태그 문장 수정, 다른 글 열기·수정, 발행, 예약 발행, 로그인 대행, 캡차·인증 우회, 한 번에 여러 글 저장.
- 글에 문제가 보이면 고치지 말고 status.json의 `codex.notes`에 쓰고 state를 `blocked`로 둔다.

[끝낼 때]
1. 임시저장 글을 열어 제목이 title.txt와 같은지, 본문이 body.txt와 같은지, 사진 위치가 맞는지 확인한다.
2. status.json: state를 `draft_saved`, `codex.draft_saved`를 true, history에 시각(KST)과 by `codex`를 추가한다. queue.csv의 해당 행 state와 updated(KST)를 같이 고친다.
3. `drafts/<slug>/images/`, `drafts/<slug>/status.json`, `drafts/queue.csv`만 커밋하고 푸시한다. 커밋 메시지: `draft: <slug> 사진 추가·임시저장`
4. 나에게 보고한다: 만든 사진 파일 이름, 임시저장 시각, 태그를 넣었는지, 막힌 점.
- 저장본에서 이미지가 정상 표시되는지 확인한 뒤 로컬 이미지 파일은 삭제해 용량을 관리할 수 있다. 프롬프트와 상태 기록은 남긴다.
```
