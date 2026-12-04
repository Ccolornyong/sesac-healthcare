#!/usr/bin/env bash
# scan_secrets.sh — 커밋 전 비밀정보·개인정보 검사기 (Day05 4교시에 만듦, 수업용)
# 사용법 : bash scan_secrets.sh          → 이번에 커밋할(stage한) 파일만 검사
#          bash scan_secrets.sh --all    → 이미 커밋된 모든 파일 검사
# 출력   : 파일:줄번호와 걸린 규칙 이름만 보인다(찾은 값은 화면에 보이지 않게)
# 종료 코드: 0 = 발견 없음, 1 = 발견 있음
if [ "$1" = "--all" ]; then
  list=$(git -c core.quotepath=false ls-files)
else
  list=$(git -c core.quotepath=false diff --cached --name-only --diff-filter=ACM)
fi
n=0
r1='(api_?key|secret|token|passw(or)?d)[a-z_]*[[:space:]]*[=:][[:space:]]*[^[:space:]$]'
r2='01[016789]-?[0-9]{3,4}-?[0-9]{4}'
r3='[0-9]{6}-[1-4][0-9]{6}'
while IFS= read -r f; do
  [ -f "$f" ] || continue
  for rule in "키·비밀번호:$r1" "전화번호:$r2" "주민등록번호 모양:$r3"; do
    name=${rule%%:*}; pat=${rule#*:}
    for ln in $(grep -niE "$pat" "$f" | cut -d: -f1); do
      echo "⚠️ $f:$ln  ($name)"; n=$((n + 1))
    done
  done
done <<< "$list"
if [ "$n" -eq 0 ]; then echo "✅ 발견 없음 (검사한 파일 $(echo "$list" | grep -c .)개)"; exit 0; fi
echo "발견 $n건 → 커밋하지 말고 고친 뒤 다시 검사"; exit 1
