#!/bin/bash
# 重新產生頁面並部署到 Cloudflare Pages。只上傳網站本身，不含 _src/、工具腳本。
# 舊的 privacy.html、support.html 轉址頁也不帶：Cloudflare 會拿它們蓋掉同名資料夾，轉址由 _redirects 處理
# （那四個檔案只給 GitHub Pages 用）。
# 只想看會上傳什麼：bash deploy.sh --dry-run
set -euo pipefail
cd "$(dirname "$0")"
python3 build.py
rm -rf .dist && mkdir .dist
rsync -a --exclude='.*' --exclude='_src' --exclude='*.py' --exclude='*.sh' --exclude='__pycache__' --exclude='privacy.html' --exclude='support.html' ./ .dist/
if [ "${1:-}" = "--dry-run" ]; then (cd .dist && find . -type f | sort); exit 0; fi
npx wrangler pages deploy .dist --project-name cardvault-site --branch main --commit-dirty=true
