@echo off
title DAON TACTICAL DUAL-TUNNEL
echo [SYSTEM] 로컬 IP(192.168.3.165)를 기반으로 전술 터널을 재구축합니다...

:: ngrok.exe가 있는 폴더로 이동
cd /d "%~dp0"

:: 1. 메인 시스템 터널 (8080)
start "NGROK_MAIN" ngrok http 192.168.3.165:8080

:: 2. 기동 타격대 터널 (8081) - 🚀 로컬 IP를 명시하여 502 에러 차단
start "NGROK_EMG" ngrok http 192.168.3.165:8081

echo.
echo ✅ 터널 재매핑 완료. 핸드폰으로 다시 접속해 보십시오.
pause