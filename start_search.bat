@echo off
chcp 65001 > nul
title [DAON] Search API Engine
:: 1. 소장님의 작업 폴더로 강제 이동
cd /d "C:\Users\user\Documents\hvp"
echo ==============================================
echo 🚀 사내 DB 검색 전담 엔진 기동 중...
echo ==============================================
:: 2. 파이썬 실행
python search_api.py
pause