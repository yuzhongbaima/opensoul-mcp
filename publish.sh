#!/bin/bash
# OpenSoul MCP - GitHub Publish Script
# Usage: ./publish.sh [github_username]

REPO_NAME="opensoul-mcp"
GITHUB_USER="${1:-}"

if [ -z "$GITHUB_USER" ]; then
    read -p "GitHub username: " GITHUB_USER
fi

if [ -z "$GITHUB_USER" ]; then
    echo "Error: no username provided"
    exit 1
fi

cd "$(dirname "$0")"

if ! command -v gh &> /dev/null; then
    echo "gh CLI not found. Install from: https://cli.github.com/"
    exit 1
fi

echo "Creating GitHub repo: $GITHUB_USER/$REPO_NAME"
gh repo create "$REPO_NAME" --public --source=. --remote=origin --push
if [ $? -ne 0 ]; then
    if gh repo view "$GITHUB_USER/$REPO_NAME" &> /dev/null; then
        git remote set-url origin "https://github.com/$GITHUB_USER/$REPO_NAME.git"
        git branch -M main
        git push -u origin main
    else
        echo "Failed to create or access repo"
        exit 1
    fi
fi

echo ""
echo "Done! https://github.com/$GITHUB_USER/$REPO_NAME"
