# eRSManual · 平臺文檔操作説明平臺

類 GitBook 的文檔管理平臺：後臺管理文檔與目錄（左樹右文）、細粒度用戶授權訪問、公共分享鏈接、文檔內中文搜索。

## 技術棧

| 層級 | 技術 |
|------|------|
| 後端 | Python 3.12 + Django 5 + DRF + SimpleJWT |
| 前端 | Vue 3 + Vite + Pinia + Vue Router + Element Plus |
| 編輯器 | Vditor（M4 接入，富文本 / Markdown 雙模式） |
| 資料庫 | PostgreSQL 16 | + **pg_trgm** 中文三元組搜索 |
| 目錄樹 | django-treebeard（MP_Node 物化路徑） |
| 對象存儲 | **本地檔案系統**（媒體存於 `backend/media`，由 Django/Nginx 直接提供） |
| 部署 | Docker Compose（開發） / Docker Compose prod 或 Nginx + Gunicorn + systemd（生產） |

## 快速開始

```bash
# 1. 準備環境變數
cp .env.example .env          # 並按需修改密碼/金鑰

# 2. 啟動全部服務（首次會自動 migrate + 建立超級管理員）
docker compose up -d --build

# 3. 訪問
#    前端         http://localhost:5173
#    後端 API     http://localhost:8000/api
#    媒體檔案     http://localhost:8000/media/...
```

預設超級管理員（見 `.env`）：`admin` / `admin12345`

> 媒體採本地儲存（`backend/media`），開發由 Django 直接提供 `/media/`；本機埠 5432 若被佔用，DB 已映射為 `15432`。

## 生產部署（Ubuntu）

### 方式 A：Docker（推薦）

```bash
# 1. 準備生產環境變數（務必改金鑰/網域）
cp .env.prod.example .env.prod
vi .env.prod
#   - DJANGO_SECRET_KEY：用 python -c "import secrets;print(secrets.token_urlsafe(50))" 產生
#   - DJANGO_ALLOWED_HOSTS / DJANGO_CSRF_TRUSTED_ORIGINS：改為你的網域
#   - 各密碼

# 2. 一鍵啟動生產棧（Nginx + Gunicorn + 構建後前端 + DB）
docker compose -f docker-compose.prod.yml up -d --build

# 3. 訪問 http://<伺服器位址>（單一 80 埠入口）
```

生產棧結構：`web(Nginx:80)` → 服務前端 SPA + 直接提供 `/media/` + 反代 `/api` → `backend(Gunicorn)`；媒體存於共享卷（本地）。

### 方式 B：裸機（systemd + Nginx）

```bash
# 後端：venv + gunicorn（見 deploy/ers-backend.service）
sudo cp deploy/ers-backend.service /etc/systemd/system/
sudo systemctl enable --now ers-backend
# 前端：npm run build 後以 Nginx 服務 dist（見 deploy/nginx-site.conf）
cd frontend && npm ci && npm run build
sudo cp deploy/nginx-site.conf /etc/nginx/sites-available/eRSManual
sudo ln -s /etc/nginx/sites-available/eRSManual /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### 備份

```bash
# 手動備份（PostgreSQL + 本地媒體，保留最近 7 份）
./deploy/backup.sh

# 每日自動備份（cron）
# 0 2 * * * cd /opt/eRSManual && ./deploy/backup.sh >> ./backups/backup.log 2>&1
```

## 服務埠

| 服務 | 容器 | 宿主埠 | 說明 |
|------|------|--------|------|
| 前端 | ers-frontend | 5173 | Vite 開發服務器 |
| 後端 | ers-backend | 8000 | Django dev server + 媒體 `/media/` |
| 資料庫 | ers-db | 15432 | PostgreSQL |

## 目錄結構

```
eRSManual/
├── docker-compose.yml        # 開發環境編排
├── .env.example              # 環境變數範本
├── docker/db/                # pg_jieba 鏡像（M7 啟用）
│   ├── Dockerfile
│   └── init.sql
├── backend/                  # Django 項目
│   ├── manage.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── config/               # settings / urls / wsgi / asgi
│   └── apps/
│       ├── accounts/         # 用戶、角色、JWT 登錄
│       ├── manuals/          # 平臺文檔、章節樹、授權關係
│       ├── media_assets/     # 圖片/影片/附件
│       └── shares/           # 公共分享鏈接
└── frontend/                 # Vue 3 項目
    └── src/
        ├── api/              # Axios 封裝
        ├── stores/           # Pinia（auth）
        ├── router/           # 路由 + 鑒權守衛
        ├── layouts/          # 佈局
        └── views/            # 登錄 / 首頁 / 閱讀 / 分享 / 後臺
```

## 核心數據模型

- **User**（`accounts`）：自定義用戶，角色 `super_admin / editor / viewer`
- **Platform**（`manuals`）：一個平臺文檔
- **Section**（`manuals`，treebeard 樹）：章節目錄 + 正文（HTML/Markdown），葉節點即閱讀頁
- **UserPlatformAccess**（`manuals`）：用戶 ↔ 文檔 授權（只讀 / 可編輯）
- **Media**（`media_assets`）：上傳的圖片/影片/附件（本地儲存）
- **ShareLink**（`shares`）：公共分享鏈接，支持「整本 / 指定章節」範圍，密碼 / 過期 / 次數 / 撤銷保護

## 開發里程碑

| 階段 | 內容 | 狀態 |
|------|------|------|
| M1 | 環境 + Django/Vue 骨架 + 核心數據模型 | ✅ 已完成 |
| M2 | 認證與權限（用戶 CRUD、角色、授權中間件） | 待辦 |
| M3 | 文檔數據層 API（Platform / 章節樹 / Page CRUD） | 待辦 |
| M4 | Vditor 雙模式編輯器 + 媒體上傳 + 左樹右編輯 | 待辦 |
| M5 | 用戶↔文檔授權管理 UI + 讀者端過濾 | 待辦 |
| M6 | 公共分享鏈接（Token + 密碼 + 過期 + 次數 + 撤銷） | 待辦 |
| M7 | 文檔內中文搜索（pg_trgm 三元組 + 相似度排序 + 高亮） | ✅ 已完成 |
| M8 | GitBook 式閱讀頁完善（錨點大綱/圖片預覽/影片/附件/響應式） | ✅ 已完成 |
| M9 | 生產部署（Docker prod / Nginx + Gunicorn + systemd + 備份） | ✅ 已完成 |

## 常用命令

```bash
docker compose logs -f backend          # 查看後端日誌
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py makemigrations
docker compose exec backend python manage.py shell
docker compose down                     # 停止（保留資料卷）
docker compose down -v                  # 停止並清空資料
```
