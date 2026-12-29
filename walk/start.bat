@echo off
chcp 65001 >nul
cd /d "%~dp0"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js가 필요합니다. https://nodejs.org 에서 설치한 뒤 다시 실행해 주세요.
  pause
  exit /b 1
)
if not exist dist\index.html (
  echo 처음 실행이라 앱을 준비합니다. 인터넷 연결이 필요하며 1~2분 걸립니다.
  call npm ci && call npm run build
  if errorlevel 1 (
    echo 앱을 준비하지 못했습니다. 위의 오류 내용을 확인해 주세요.
    pause
    exit /b 1
  )
)
node serve.mjs %*
pause
