# drafts/ (Codex 인계 대기 공간)

글(`posts/`)을 Codex가 사진을 붙여 네이버에 임시저장하도록 넘기는 폴더입니다. 규칙은 `docs/DRAFT_PIPELINE.md` 한 곳에만 있고, Codex에게 줄 작업 지시는 `CODEX_TASK.md`에 있습니다. 여기에는 규칙을 적지 않습니다.

- 정기 실행(1시간 간격) 프롬프트: `CODEX_SCHEDULE.md`
- 대기열: `queue.csv` (state가 `ready_for_codex`면 Codex가 처리할 차례)
- 꾸러미 만들기: `cd blog-posting-project && python scripts/make_draft_package.py posts/<파일>_naver.txt`
- `<slug>/`의 `title.txt`·`body.txt`·`tags.txt`·`meta.json`·`image_brief.md`는 자동 생성물이라 손으로 고치지 않습니다
