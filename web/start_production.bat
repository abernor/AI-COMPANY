@echo off
cd /d %~dp0
setlocal

if not exist .env (
  echo Create .env from .env.example before starting.
  exit /b 1
)

echo Building Docker images...
docker compose build

if errorlevel 1 (
  echo Docker compose build failed.
  exit /b 1
)

echo Starting production services...
docker compose up -d

if errorlevel 1 (
  echo Docker compose up failed.
  exit /b 1
)

echo Production services started.

docker compose ps
endlocal
