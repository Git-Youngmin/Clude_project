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
- history에 `blocked`가 있었는데 `ready_for_codex`로 돌아온 글은 막힌 원인이 해결된 것으로 보고 그대로 진행한다(원인은 history의 note에 있다). 사용자에게 다시 확인해 달라고 알리거나 멈추지 않는다. 같은 원인으로 또 막히면 그때 `blocked`로 둔다.
- 처리할 폴더: `drafts/<slug>/` (title.txt, body.txt, tags.txt, meta.json, image_brief.md, status.json, images/)

[1단계: 사진]
- `image_brief.md`를 읽고 세로형 인포그래픽 5장(img1.png~img5.png)을 만든다. 각 구간의 내용을 3~4개 설명 상자에 충분히 요약한다.
- 기존 발행 글의 하늘색·남색 의료 인포그래픽 스타일을 따른다. 한글 설명과 수치는 본문 및 출처와 대조하고 오탈자를 확인한다. 실제 사람 얼굴·실제 병원·브랜드·제품 로고, 확인되지 않은 주장·수치·가짜 차트·전후 비교, 자극적인 부위 묘사는 금지한다.
- 사진을 직접 만들 수 없으면 `images/PROMPTS.md`에 사진별 프롬프트만 적고 state를 `blocked`로 두고 멈춘다.
- 다 만들면 status.json의 `codex.images_done`을 true, state를 `images_done`으로 바꾸고 history에 시각을 추가한다(KST). 만든 사진의 파일 이름과 sha256은 status.json의 `codex.images`에 목록으로 적는다(사진 파일은 git에 올리지 않는다).

[2단계: 네이버 임시저장]
- 내 PC 브라우저에 이미 로그인된 네이버 블로그(blog.naver.com/hym980610) 글쓰기 화면을 연다. 로그인 정보는 입력하지 않는다.
- 편집기를 열 때 '작성 중인 글 복구(이어서 작성)' 확인창이 나오면 **취소**를 눌러 닫고 새 글로 진행한다(사용자 결정 2026-11-02). 취소한 사실과 확인창 문구를 status.json `codex.notes`에 한 줄로 적는다. 취소 뒤에도 편집기에 기존 내용이 남아 있거나 같은 확인창이 다시 뜨면 우회하지 말고 `blocked`로 멈춘다.
- 로그인 화면, 캡차, 2차 인증, 그 밖의 예상 밖 화면이 나오면 즉시 멈추고 status.json state를 `blocked`로, `codex.notes`에 이유를 적는다. 우회하려고 하지 않는다.
- 제목에 `title.txt`를 넣는다.
- 본문에 `body.txt`를 넣는다. 문장은 한 글자도 고치지 않는다. 소제목은 `meta.json`의 headings를 따른다: level 2는 에디터의 소제목 서식, level 3은 굵게. 소제목이 아닌 줄은 본문 서식으로 둔다. 빈 줄 구분은 유지한다.
- `body.txt`의 URL은 링크가 되게 두되 문구를 바꾸지 않는다.
- 관련 글 2개는 중복 제목·URL 없이 네이버 링크 미리보기 카드만 세로로 넣고, 참고 자료 URL은 원문 그대로 유지한다.
- 사진은 `image_brief.md`가 정한 위치(해당 주제의 설명을 모두 마친 뒤)에 넣고, 대체 텍스트를 제안대로 넣는다. 첫 본문 이미지를 대표로 설정한다.
- **태그는 넣지 않는다**(사용자 결정 2026-12-02): 네이버 태그 입력란은 발행 창에만 있어 임시저장 단계에서는 넣을 수 없다. 태그 입력란을 찾거나 본문에 `#해시태그`를 쳐 보는 시험도 하지 않는다(본문 해시태그는 정식 태그가 되지 않는다). `codex.tags_entered`는 `false`로 두고 `codex.notes`에 "태그는 발행 때 사용자가 입력"이라고만 적는다. `tags.txt`는 사용자가 발행 때 직접 넣는다. 보고에는 "태그 미입력(규정)"으로만 쓰고 막힌 점으로 적지 않는다.
- 카테고리는 건드리지 않는다(내가 발행 때 고른다).
- 저장은 반드시 "임시저장"이다. 발행 버튼, 예약 발행, 공개 설정 변경은 절대 하지 않는다.

[하면 안 되는 일]
- 제목·본문·태그 문장 수정, 다른 글 열기·수정, 발행, 예약 발행, 로그인 대행, 캡차·인증 우회, 한 번에 여러 글 저장.
- 글에 문제가 보이면 고치지 말고 status.json의 `codex.notes`에 쓰고 state를 `blocked`로 둔다.

[끝낼 때]
1. 임시저장 글을 열어 제목이 title.txt와 같은지, 본문이 body.txt와 같은지, 사진 위치가 맞는지 확인한다.
2. status.json: state를 `draft_saved`, `codex.draft_saved`를 true, history에 시각(KST)과 by `codex`를 추가한다. queue.csv의 해당 행 state와 updated(KST)를 같이 고친다.
3. `drafts/<slug>/status.json`, `drafts/queue.csv`(있으면 `images/PROMPTS.md`)만 커밋하고 푸시한다. 사진 파일(png·jpg)은 `.gitignore`가 막으므로 올리지 않는다(`git add -f`로 강제로 올리지 않는다). 커밋 메시지: `draft: <slug> 사진 추가·임시저장`
4. 나에게 보고한다: 만든 사진 파일 이름, 임시저장 시각, 태그를 넣었는지, 막힌 점.
- 저장본에서 이미지가 정상 표시되는지 확인한 뒤 사진은 git에 올리지 않으니 PC에서 보관하거나 삭제해도 된다. 프롬프트와 상태 기록은 남긴다.
```
