@echo off
cd /d "%~dp0"
if not exist .env copy .env.example .env
echo Starting Custom MCP CRM Agent...
docker compose up --build
pause
