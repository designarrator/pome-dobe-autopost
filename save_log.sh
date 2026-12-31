# 올린 기록(posted/)을 저장소에 남긴다. 그사이 다른 커밋이 올라왔으면 받아서 다시 민다.
[ -d posted ] || exit 0
git config user.name autopost; git config user.email autopost@users.noreply.github.com
git add posted
git diff --cached --quiet && exit 0
git commit -qm "올린 기록"
for i in 1 2 3 4 5; do git pull -q --rebase && git push -q && exit 0; sleep "${RETRY_SLEEP:-10}"; done
echo "기록을 저장소에 못 남김(다음 실행은 계정에 올라간 글을 직접 보고 두 번 올리지 않음)"; exit 1
