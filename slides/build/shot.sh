#!/bin/sh
# usage: shot.sh <out.png> <query>
D="$(cd "$(dirname "$0")" && pwd)"
W=$(cygpath -w "$D")
URL="file:///$(echo "$W" | tr '\\' '/')/bg-studio.html?$2"
"/c/Program Files/Google/Chrome/Application/chrome.exe" --headless=new --disable-gpu-sandbox --use-angle=swiftshader --enable-unsafe-swiftshader \
  --hide-scrollbars --force-device-scale-factor=1.6 --window-size=1200,675 --virtual-time-budget=3000 \
  --user-data-dir="$W\\chrome-prof" --screenshot="$W\\$1" "$URL" >/dev/null 2>&1
