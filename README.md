# 포메와 도베 자동 올리기 (기본 꺼짐)

매일 밤 9시(한국)에 `schedule.json`의 그날 화를 인스타(사진 10장+캡션)와 스레드(사진 10장 본글+답글 이어 달기)에 올린다.

- `stage.py` 금고의 완성 슬라이드·캡션·스레드 글을 `posts/날짜/`로 모은다(캡션 고치면 다시 돌림).
- `post.py` 그날 것을 올린다. 기본은 시험 모드. 저장소 변수 `AUTOPOST=on` + 깃허브 액션에서만 실제로 올림. 올린 곳은 `posted/날짜.json`에 남겨 두 번 안 올림.
- 사진 주소: 깃허브 페이지(`designarrator.github.io/pome-dobe-autopost/posts/...`). 메타 API는 공개 주소의 사진만 가져간다.

## 켜기 전에 다혜가 화면에서 누를 것
1. 인스타 pome.dobe를 프로페셔널(크리에이터) 계정으로 전환.
2. developers.facebook.com에서 앱 만들기 → «Instagram API(인스타그램 로그인)»과 «Threads API» 사용 사례 추가 → pome.dobe로 권한 허용 → 긴 수명 토큰 2개 받기.
3. 깃허브 저장소 → Settings → Secrets → `IG_TOKEN` `IG_USER_ID` `THREADS_TOKEN` `THREADS_USER_ID` 붙여넣기.
4. Settings → Variables → `AUTOPOST` = `on` (끄려면 지우거나 off).

토큰은 60일이면 끝난다. 끝나기 전에 다시 받아 붙여넣기.
