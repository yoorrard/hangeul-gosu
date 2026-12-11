#!/usr/bin/env bash
# 렌더러(rhwp) 준비. 쪽수 세기, 꼬리 줄 찾기, 쪽 채움(autofit.py), 차례 쪽 번호(toc.py)에 쓴다.
#   bash tools/setup_renderer.sh
# 하는 일: @rhwp/core(MIT)의 rhwp.js와 rhwp_bg.wasm을 tools/rhwp_www/에 넣고, 파이썬 꾸러미와 chromium을 설치한다.
# 글꼴: 렌더러는 그 컴퓨터에 깔린 글꼴로 글자 너비를 잰다. 맑은 고딕이 없는 컴퓨터에서는 줄 나눔이 한글과 조금 다르게 나온다.
#       함초롬돋움 woff가 있으면 tools/rhwp_www/hcrdotum-normal.woff로 넣는다(없어도 돈다).
set -e
if [ -n "$GOSU_RENDER_CMD" ]; then      # 다른 쪽 그리기 명령을 갖춘 곳(스킬을 넣어 둔 서비스 등): 크롬 렌더러를 겹쳐 받지 않는다
  echo "GOSU_RENDER_CMD가 있어 준비하지 않습니다. 쪽 그림은 그 명령으로 그립니다(refs/external-tools.md)."
  exit 0
fi
HERE="$(cd "$(dirname "$0")" && pwd)"
TMP="$(mktemp -d)"
echo "[1/3] @rhwp/core 내려받기"
( cd "$TMP" && npm init -y >/dev/null 2>&1 && npm install --silent @rhwp/core@^0.9.1 )
cp "$TMP/node_modules/@rhwp/core/rhwp.js" "$TMP/node_modules/@rhwp/core/rhwp_bg.wasm" "$HERE/rhwp_www/"
cp "$TMP/node_modules/@rhwp/core/LICENSE" "$HERE/rhwp_www/RHWP_LICENSE" 2>/dev/null || true
rm -rf "$TMP"
# 쪽 그림용 화면 글꼴(선택): Pretendard(SIL OFL 1.1). 한컴 윤고딕·HY헤드라인처럼 한글에만 있는 글꼴을 쪽 그림에서 비슷한 굵기로 그린다.
( cd "$TMP" 2>/dev/null || TMP="$(mktemp -d)"; cd "$TMP" && npm pack --silent pretendard@1.3.9 >/dev/null 2>&1 && tar -xzf pretendard-1.3.9.tgz && \
  for w in Light Regular Medium SemiBold Bold ExtraBold; do cp "package/dist/web/static/woff2/Pretendard-$w.woff2" "$HERE/rhwp_www/pret-$w.woff2"; done && \
  ( cp package/dist/LICENSE.txt "$HERE/rhwp_www/PRETENDARD_LICENSE.txt" 2>/dev/null || cp package/LICENSE.txt "$HERE/rhwp_www/PRETENDARD_LICENSE.txt" ) ) || echo "  Pretendard를 받지 못함(없어도 돈다)"
echo "[2/3] 파이썬 꾸러미(playwright, lxml, pillow)"
python3 -m pip install --quiet playwright lxml pillow 2>/dev/null || python3 -m pip install --quiet --break-system-packages playwright lxml pillow
echo "[3/3] chromium"
if [ -n "$CHROME" ] || [ -x /usr/bin/google-chrome ]; then
  echo "  크롬이 있어 건너뜀"
else
  python3 -m playwright install chromium
fi
echo "끝. 시험: python3 tools/render.py samples/out/sample_formal.hwpx /tmp/gosu_render"
