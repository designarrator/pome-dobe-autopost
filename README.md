# 포메와 도베 자동 올리기 (기본 꺼짐)

밤 9시(한국)에 아직 안 올린 화 가운데 가장 앞의 것을 인스타(사진 10장+캡션)와 스레드(사진 10장 본글+답글)에 하룻밤 한 화씩 올린다.

- `schedule.json`의 날짜는 «이날보다 먼저 올리지 않는다»는 뜻. 하루 밀리면 뒤 화도 하루씩 밀리고, 건너뛰는 화는 없다. 날짜를 다시 짤 필요가 없다.
- `stage.py` 금고의 완성 슬라이드·캡션·스레드 글을 `posts/날짜/`로 모은다(캡션을 고치면 다시 돌리고 푸시).
- `post.py` 기본은 시험 모드. 저장소 변수 `AUTOPOST=on` + 깃허브 액션에서만 실제로 올린다. 밤 9시~자정에만 올린다.
- 두 번 안 올리기: `posted/N화.json` 기록 + 올리기 직전에 계정의 최근 글 25개와 대조. 손으로 먼저 올린 화도 알아보고 넘어간다.
- 깃허브 예약은 몇 시간씩 늦게 돈다. 그래서 30분마다 걸어 두고 18~21시에 도착한 실행이 9시까지 기다린다.
- `test_post.py` 가짜 인터넷·시계로 돌리는 검사. 고치면 꼭 돌린다.
- 사진 주소: 깃허브 페이지(`designarrator.github.io/pome-dobe-autopost/posts/...`). 메타 API는 공개 주소의 사진만 가져간다.

## 켜기 전
1. 인스타 pome.dobe를 비즈니스 포트폴리오 «Palo & Alto»에 추가(프로페셔널 계정이어야 함).
2. 메타 앱 «pome dobe autopost»에서 시스템 사용자 «pome dobe autopost» 토큰(인스타, instagram_basic·instagram_content_publish)과 스레드 토큰을 받는다. 둘 다 60일짜리라 끝나기 전에 새로 받아 넣는다(2027-01-01에 만듦 → 3월 초 전).
3. 저장소 Settings → Secrets에 `IG_TOKEN` `THREADS_TOKEN` 붙여넣기.
4. Actions → «연결 확인 (안 올림)» 실행 → 둘 다 «연결됨».
5. Settings → Variables → `AUTOPOST` = `on`.

끄기: `AUTOPOST`를 off로 바꾸고, Actions에서 기다리는 중인 실행이 있으면 취소한다.
