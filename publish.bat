@echo off
:: OpenSoul MCP - GitHub Publish Script
:: Usage: publish.bat [github_username]

setlocal enabledelayedexpansion
set "REPO_DIR=%~dp0"
set "REPO_NAME=opensoul-mcp"

if "%~1"=="" (
    set /p GITHUB_USER="GitHub username: "
) else (
    set "GITHUB_USER=%~1"
)

if "%GITHUB_USER%"=="" (
    echo Error: no username provided
    exit /b 1
)

cd /d "%REPO_DIR%"

where gh >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo gh CLI not found. Install from: https://cli.github.com/
    exit /b 1
)

echo Creating GitHub repo: %GITHUB_USER%/%REPO_NAME%
gh repo create %REPO_NAME% --public --source=. --remote=origin --push
if %ERRORLEVEL% neq 0 (
    gh repo view %GITHUB_USER%/%REPO_NAME% >nul 2>&1
    if %ERRORLEVEL%==0 (
        git remote set-url origin https://github.com/%GITHUB_USER%/%REPO_NAME%.git
        git branch -M main
        git push -u origin main
    ) else (
        echo Failed to create or access repo
        exit /b 1
    )
)

echo.
echo Done! https://github.com/%GITHUB_USER%/%REPO_NAME%
