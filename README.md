# MMI · 平臺文檔操作説明平臺

類 GitBook 的文檔管理平臺：後臺管理文檔與目錄（左樹右文）、細粒度用戶授權訪問、公共分享鏈接、文檔內中文搜索。

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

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

## 環境配置

### 環境變數總覽

| 變數 | 說明 | 開發預設值 | 生產建議 |
|------|------|-----------|---------|
| `DJANGO_SECRET_KEY` | Django 簽名金鑰 | 開發用固定值 | 隨機 50 字元以上 |
| `DJANGO_DEBUG` | 除錯模式 | `True` | `False` |
| `DJANGO_ALLOWED_HOSTS` | 允許的 Host | `localhost,127.0.0.1,backend` | 你的網域 |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | CSRF 信任來源 | 空 | 你的網域含協定 |
| `POSTGRES_DB` | 資料庫名稱 | `mmi` | 同左 |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` | 資料庫帳密 | `mmi` / `mmi_secret_change_me` | 改為強密碼 |
| `JWT_ACCESS_TTL_MINUTES` | Access Token 有效期 | `60` | 60~120 |
| `JWT_REFRESH_TTL_DAYS` | Refresh Token 有效期 | `7` | 7~30 |
| `VITE_API_BASE` | 前端 API 位址 | `http://localhost:8000/api` | `/api`（相對路徑） |
| `WEB_PORT` | Nginx 對外埠（僅生產） | - | `80` |
| `COOKIE_SECURE` | Secure Cookie（僅生產） | - | 有 HTTPS 則 `True` |

### 系統依賴

**後端（Python 3.12+）：**
- `libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 libffi-dev`（weasyprint PDF 生成）
- `libldap2-dev libsasl2-dev gcc`（LDAP 認證）
- `fonts-noto-cjk`（中文字體，PDF 中文渲染）
- 安裝命令：`apt-get install -y libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 libffi-dev libldap2-dev libsasl2-dev gcc fonts-noto-cjk`

**前端（Node.js 22+）：**
- Vite 開發伺服器（開發）
- N ginx（生產，服務 SPA）

## 快速開始（開發環境）

```bash
# 1. 複製環境變數範本
cp .env.example .env

# 2. 修改 .env 中的密碼與金鑰（可選）
#    - 至少改 POSTGRES_PASSWORD
#    - 生產環境務必改 DJANGO_SECRET_KEY

# 3. 啟動全部服務（首次會自動 migrate + 建立超級管理員）
docker compose up -d --build

# 4. 訪問
#    前端         http://localhost:5173
#    後端 API     http://localhost:8000/api
#    媒體檔案     http://localhost:8000/media/...
```

預設超級管理員（見 `.env`）：`mmiadmin` / `mmiadmin123`

> 媒體採本地儲存（`backend/media`），開發由 Django 直接提供 `/media/`；本機埠 5432 若被佔用，DB 已映射為 `15432`。

### 開發環境架構

```
前端 (Vite:5173) ──HTTP──> 後端 (Django dev server:8000) ──> DB (PostgreSQL:5432)
                                │
                                └── 媒體目錄 (backend/media)
```

## 生產部署（Ubuntu）

### 方式 A：Docker Compose 生產棧（推薦）

生產棧結構：`web(Nginx:80)` → 服務前端 SPA + 直接提供 `/media/` + 反代 `/api` → `backend(Gunicorn)`；媒體存於共享卷（本地）。

```bash
# 1. 克隆項目
git clone <repo-url> /opt/MMI
cd /opt/MMI

# 2. 準備生產環境變數（務必改金鑰/網域）
cp .env.prod.example .env.prod
vi .env.prod
```

**`.env.prod` 必改項目：**

```bash
# 產生安全金鑰（至少 50 字元）
python -c "import secrets;print(secrets.token_urlsafe(50))"
# 將輸出貼入 DJANGO_SECRET_KEY

# 你的網域（多個以逗號分隔）
DJANGO_ALLOWED_HOSTS=docs.example.com,mmi.example.com

# CSRF 信任來源（含協定）
DJANGO_CSRF_TRUSTED_ORIGINS=https://docs.example.com,https://mmi.example.com

# 資料庫密碼（改為強密碼）
POSTGRES_PASSWORD=<至少 16 字元隨機密碼>

# 若已有 HTTPS，啟用 secure cookie
COOKIE_SECURE=True

# Nginx 對外埠（預設 80）
WEB_PORT=80
```

```bash
# 3. 一鍵啟動生產棧
docker compose -f docker-compose.prod.yml up -d --build

# 4. 訪問 http://<伺服器位址>（單一 80 埠入口）
```

**生產 Docker 容器說明：**

| 容器 | 服務 | 說明 |
|------|------|------|
| `mmi-db` | PostgreSQL 16 | 資料庫，僅叢集內可連 |
| `mmi-backend` | Gunicorn + Django | 後端 API，僅 Nginx 可連 |
| `mmi-web` | Nginx | 單一入口：SPA + /media/ + 反代 /api |

**多階段建構說明：** `web` 容器使用多階段 Dockerfile，Stage 1 在建構容器中 `npm run build` 產生前端靜態檔案，Stage 2 將 `dist/` 複製到 Nginx 映像並啟動。後端容器使用 Gunicorn 啟動，啟動順序為 `migrate` → `collectstatic` → `ensure_superuser` → `gunicorn`。

**資料持久化：** `db_data` 卷保存 PostgreSQL 資料；`media_data` 卷由 `mmi-backend`（寫入）與 `mmi-web`（讀取）共享。

#### 生產環境日常操作

```bash
# 查看日誌
docker compose -f docker-compose.prod.yml logs -f       # 全部
docker compose -f docker-compose.prod.yml logs -f backend  # 僅後端

# 重啟服務
docker compose -f docker-compose.prod.yml restart backend

# 更新部署（拉取最新程式碼後重新建構）
git pull
docker compose -f docker-compose.prod.yml up -d --build

# 資料庫備份（手動）
docker exec mmi-db pg_dump -U mmi -d mmi --no-owner --clean | gzip > backup_$(date +%Y%m%d).sql.gz

# 進入後端容器除錯
docker compose -f docker-compose.prod.yml exec backend python manage.py shell
```

### 方式 B：裸機部署（systemd + Nginx）

適用於已自行安裝 PostgreSQL、Python、Node.js 等依賴的環境。

```bash
# ===== 前置準備 =====
# 安裝系統依賴（Ubuntu 22.04+）
apt-get update
apt-get install -y python3.12 python3.12-venv python3-pip \
  libpango-1.0-0 libpangocairo-1.0-0 libgdk-pixbuf-2.0-0 \
  libffi-dev libldap2-dev libsasl2-dev gcc \
  fonts-noto-cjk nginx nodejs npm

# 建立專案目錄
mkdir -p /opt/MMI
# 將專案程式碼放入 /opt/MMI（可透過 git clone 或 rsync 等）

# ===== 後端部署 =====
cd /opt/MMI/backend

# 建立 Python 虛擬環境並安裝依賴
python3.12 -m venv /opt/MMI/.venv
source /opt/MMI/.venv/bin/activate
pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 複製並修改環境變數
cp /opt/MMI/.env.prod.example /opt/MMI/.env.prod
vi /opt/MMI/.env.prod
# 注意：POSTGRES_HOST 需改為 PostgreSQL 實際位址（非 Docker 模式下的 'db'）

# 執行資料庫遷移
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py ensure_superuser

# 建立 systemd 服務
sudo cp /opt/MMI/deploy/mmi-backend.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mmi-backend

# ===== 前端部署 =====
cd /opt/MMI/frontend
npm ci
npm run build
# 建構產物在 frontend/dist/

# ===== Nginx 配置 =====
# 修改 nginx-site.conf 中的 server_name、路徑等
vi /opt/MMI/deploy/nginx-site.conf

sudo cp /opt/MMI/deploy/nginx-site.conf /etc/nginx/sites-available/MMI
sudo ln -s /etc/nginx/sites-available/MMI /etc/nginx/sites-enabled/
# 移除此預設站點（避免衝突）
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

#### systemd 服務詳解

服務定義於 `deploy/mmi-backend.service`：

| 項目 | 值 | 說明 |
|------|-----|------|
| `User` / `Group` | `www-data` | 使用 www-data 確保檔案權限一致 |
| `WorkingDirectory` | `/opt/MMI/backend` | Django 專案目錄 |
| `EnvironmentFile` | `/opt/MMI/.env.prod` | 生產環境變數 |
| `ExecStart` | Gunicorn `127.0.0.1:8000` | 僅繫結本機，由 Nginx 反向代理 |
| `Workers` | `3` | Gunicorn worker 數（建議 = CPU 核心數 × 2 + 1） |
| `Type` | `notify` | Gunicorn 支援 systemd notificatio n |

常見操作：

```bash
sudo systemctl status mmi-backend           # 查看狀態
sudo systemctl restart mmi-backend          # 重啟
sudo journalctl -u mmi-backend -f           # 查看即時日誌
```

#### 裸機 Nginx 配置要點

站點配置位於 `deploy/nginx-site.conf`，關鍵配置說明：

```
server_name your-domain.com;        # ← 改為你的網域
root /opt/MMI/frontend/dist;        # 前端建構產物目錄

location / {
    try_files $uri $uri/ /index.html;  # SPA history fallback
}

location /media/ {
    alias /opt/MMI/backend/media/;     # 媒體檔案目錄
}

location ~ ^/(api|static)/ {
    proxy_pass http://127.0.0.1:8000;  # 反代至 Gunicorn
}
```

> **權限注意**：確保 Nginx 工作進程（通常 `www-data`）對 `backend/media/` 目錄有讀取權限：
> ```bash
> sudo chown -R www-data:www-data /opt/MMI/backend/media
> sudo chmod -R 755 /opt/MMI/backend/media
> ```

### HTTPS 配置

#### Docker 生產部署

在 Nginx 容器外使用反向代理（如 Caddy、Traefik、Cloudflare Tunnel）終止 TLS，或掛載憑證至 Nginx 容器並修改 nginx.conf。

**使用 Let's Encrypt + certbot 範例（Docker）：**

```bash
# 1. 停止佔用 80 埠的容器
docker compose -f docker-compose.prod.yml down web

# 2. 取得憑證
certbot certonly --standalone -d docs.example.com

# 3. 自訂 nginx-ssl.conf，掛載至容器
#    並在 docker-compose.prod.yml 中增加 volumes 掛載憑證

# 4. 重新啟動
docker compose -f docker-compose.prod.yml up -d --build web
```

#### 裸機部署

```bash
# 使用 certbot 自動取得並配置
sudo apt-get install -y certbot python3-certbot-nginx
sudo certbot --nginx -d docs.example.com

# certbot 會自動修改 nginx-site.conf 加入 SSL 相關配置
# 憑證到期前會自動續約（systemd timer）
```

### PostgreSQL 配置

**預設連接資訊（Docker 部署）：**

| 項目 | 開發 | 生產 |
|------|------|------|
| 主機 | `db`（Docker 內部） | `db`（Docker 內部） |
| 埠 | `15432`（宿主）→ `5432`（容器） | `5432`（容器內部） |
| 使用者 | `mmi` | `mmi` |
| 資料庫 | `mmi` | `mmi` |

**裸機部署注意：** 修改 `.env.prod` 中的 `POSTGRES_HOST` 為 PostgreSQL 實際位址（如 `localhost` 或遠端 IP）。

**擴展配置（如欲使用 pg_jieba 中文分詞）：**

```bash
# 於 docker-compose.yml 取消註解 db 服務 build 段：
# build:
#   context: ./docker/db
# 此 Dockerfile 會編譯安裝 pg_jieba 擴展
```

### 備份與還原

#### 自動備份腳本

`deploy/backup.sh` 支援 PostgreSQL + 本地媒體一次性備份：

```bash
# 基本用法（備份至 ./backups/，保留最近 7 份）
./deploy/backup.sh

# 自訂備份目錄與保留份數
BACKUP_DIR=/data/backups KEEP=14 ./deploy/backup.sh

# 指定環境變數檔案（預設自動偵測 .env.prod）
ENV_FILE=/opt/MMI/.env.prod ./deploy/backup.sh
```

**每日自動備份（cron）：**

```bash
crontab -e
# 加入下行（每天凌晨 2 點執行）：
0 2 * * * cd /opt/MMI && ./deploy/backup.sh >> ./backups/backup.log 2>&1
```

**備份產物結構：**

```
backups/
├── 20240716_020001/
│   ├── db.sql.gz          # PostgreSQL dump（gzip 壓縮）
│   ├── media/             # 媒體檔案目錄副本
│   │   ├── uploads/...
│   │   └── avatars/...
│   └── DONE.txt           # 備份完成標記
├── 20240715_020002/       # 前一日備份
└── ...
```

#### 還原操作

```bash
# 還原 PostgreSQL
gunzip -c backups/20240716_020001/db.sql.gz | docker exec -i mmi-db psql -U mmi -d mmi

# 還原媒體檔案
cp -a backups/20240716_020001/media/. backend/media/
```

## 服務埠

| 服務 | 容器 | 宿主埠 | 說明 |
|------|------|--------|------|
| 前端 | mmi-frontend | 5173 | Vite 開發服務器 |
| 後端 | mmi-backend | 8000 | Django dev server + 媒體 `/media/` |
| 資料庫 | mmi-db | 15432 | PostgreSQL |
| Nginx | mmi-web | 80（生產） | 單一入口（SPA + API + 媒體） |

## 目錄結構

```
MMI/
├── docker-compose.yml        # 開發環境編排
├── docker-compose.prod.yml   # 生產環境編排
├── .env.example              # 開發環境變數範本
├── .env.prod.example         # 生產環境變數範本
├── docker/db/                # pg_jieba 鏡像（可選，預設用 pg_trgm）
│   ├── Dockerfile
│   └── init.sql
├── nginx/                    # 生產 Nginx 配置
│   ├── Dockerfile            # 多階段建構：前端建構 + Nginx 映像
│   └── nginx.conf
├── backend/                  # Django 項目
│   ├── manage.py
│   ├── requirements.txt
│   ├── Dockerfile
│   ├── config/               # settings / urls / wsgi / asgi
│   ├── templates/            # Django 模板
│   └── apps/
│       ├── accounts/         # 用戶、角色、JWT 登錄、LDAP
│       ├── manuals/          # 平臺文檔、章節樹、授權關係、搜索
│       ├── media_assets/     # 圖片/影片/附件
│       ├── shares/           # 公共分享鏈接
│       └── sitesettings/     # 站點全局設定
├── frontend/                 # Vue 3 項目
│   ├── package.json
│   ├── vite.config.js
│   ├── Dockerfile
│   └── src/
│       ├── api/              # Axios 封裝
│       ├── stores/           # Pinia（auth, siteConfig）
│       ├── router/           # 路由 + 鑒權守衛
│       ├── layouts/          # 佈局
│       ├── components/       # 通用元件
│       └── views/            # 登錄 / 首頁 / 閱讀 / 分享 / 後臺
├── deploy/                   # 裸機部署腳本與配置
│   ├── backup.sh             # 備份腳本
│   ├── mmi-backend.service   # systemd 服務單元
│   └── nginx-site.conf       # 裸機 Nginx 站點配置
└── docker/
    └── db/
        ├── Dockerfile        # pg_jieba 自訂映像（可選）
        └── init.sql          # 資料庫初始化（啟用 pg_trgm）
```

## 核心數據模型

- **User**（`accounts`）：自定義用戶，角色 `super_admin / editor / viewer`，支援 LDAP 同步
- **Platform**（`manuals`）：一個平臺文檔，含多語言支援、Logo、版權資訊
- **Section**（`manuals`，treebeard 樹）：章節目錄 + 正文（HTML/Markdown），葉節點即閱讀頁
- **SectionTranslation / PlatformTranslation**：章節與文檔的多語言翻譯
- **UserPlatformAccess**（`manuals`）：用戶 ↔ 文檔 授權（只讀 / 可編輯）
- **Media / MediaFolder**（`media_assets`）：上傳的圖片/影片/附件（本地儲存）
- **ShareLink**（`shares`）：公共分享鏈接，支持「整本 / 指定章節」範圍，密碼 / 過期 / 次數 / 撤銷保護
- **Changelog / ChangelogTranslation**：更新日志與多語言翻譯
- **CustomerSupport / CustomerSupportTranslation**：客服支援資訊與翻譯
- **SiteSetting**（`sitesettings`）：站點全局設定（含 LDAP 配置）

## 權限體系

| 角色 | 權限 |
|------|------|
| `super_admin` | 全部權限：用戶 CRUD、授權管理、文檔 CRUD、站點設定 |
| `editor` | 文檔 CRUD、章節編輯、翻譯管理、媒體管理等 |
| `viewer` | 僅查看被授權的文檔（只讀） |
| 分享鏈接訪客 | 免登錄訪問指定範圍文檔（密碼/過期/次數保護） |

## 多語言翻譯

編輯文檔時支持將章節內容自動翻譯為其他語言。系統內置多個翻譯接口，可在編輯器中即時切換。

### 支持的翻譯接口

| 接口 | 需要密鑰 | 說明 |
|------|----------|------|
| **MyMemory** | 否 | 免費，無需配置，有每日使用限額 |
| **Google Translate** | API Key | 質量高、穩定，需申請 Cloud Translation API |
| **DeepL** | Auth Key | 翻譯質量最好，支持免費 Key（以 `:fx` 結尾） |
| **騰訊翻譯** | SecretId + SecretKey | 中文翻譯質量好，需開通騰訊機器翻譯服務 |
| **百度翻譯** | App ID + 密碼 | 中文翻譯質量好，需開通百度翻譯高級版 |
| **火山翻譯** | Access Key + Secret Key | 字節跳動旗下，支持多語言 |
| **阿里云翻譯** | AccessKey ID + AccessKey Secret | 每月免費 100 萬字符，支持通用版/專業版 |

### 配置方式

1. 打開文檔編輯器，切換到非預設語言（如英文）
2. 語言標籤右側會顯示當前翻譯接口名稱（如「MyMemory」）
3. 點擊接口名稱按鈕，打開翻譯接口設置對話框
4. 選擇目標接口，填入對應的 API 密鑰，點擊保存

> 密鑰保存在瀏覽器 `localStorage` 中，不會上傳到服務器。更換瀏覽器或清除緩存後需重新配置。

### 使用方式

- **首次切換語言**：自動調用當前翻譯接口翻譯章節內容
- **重新翻譯**：點擊「重新翻譯」按鈕，用當前接口重新翻譯
- **手動編輯**：翻譯後可直接在編輯器中修改和調整

### PDF 導出

文檔管理頁面支持將文檔導出為 PDF，可選擇導出語言。PDF 包含：

- **封面**：平台 Logo + 標題 + 說明
- **目錄大綱**：帶自動編號（頂層用一、二、三；子層用 1.1、1.1.1），可點擊跳轉
- **正文**：章節標題帶編號，支持圖片、表格、代碼塊等
- **PDF 書籤**：h1/h2/h3 自動生成層級書籤，支持在 PDF 閱讀器側邊欄查看

```bash
# 後端依賴（PDF 生成）
pip install weasyprint==61.2 pydyf==0.10.0
# Docker 環境需安裝系統字體：fonts-noto-cjk
```

## LDAP 整合

MMI 支援透過 LDAP 進行使用者認證與同步。

### 啟用 LDAP

1. 以超級管理員登入後端，進入「站點設定」
2. 啟用「LDAP 認證」開關
3. 填入 LDAP 伺服器位址、Base DN、繫結帳密等配置

### 用戶同步

系統提供 `sync_ldap_users` 管理命令，用於從 LDAP 伺服器匯入用戶：

```bash
# Docker 環境
docker compose exec backend python manage.py sync_ldap_users

# 裸機環境
cd /opt/MMI/backend && source /opt/MMI/.venv/bin/activate && python manage.py sync_ldap_users
```

認證流程：使用者登入時，若 LDAP 啟用則優先嘗試 LDAP 認證，失敗後回退本地資料庫。

## 開發里程碑

| 階段 | 內容 | 狀態 |
|------|------|------|
| M1 | 環境 + Django/Vue 骨架 + 核心數據模型 | ✅ 已完成 |
| M2 | 認證與權限（用戶 CRUD、角色、授權中間件） | ✅ 已完成 |
| M3 | 文檔數據層 API（Platform / 章節樹 / Page CRUD） | ✅ 已完成 |
| M4 | Vditor 雙模式編輯器 + 媒體上傳 + 左樹右編輯 | ✅ 已完成 |
| M5 | 用戶↔文檔授權管理 UI + 讀者端過濾 | ✅ 已完成 |
| M6 | 公共分享鏈接（Token + 密碼 + 過期 + 次數 + 撤銷） | ✅ 已完成 |
| M7 | 文檔內中文搜索（pg_trgm 三元組 + 相似度排序 + 高亮） | ✅ 已完成 |
| M8 | GitBook 式閱讀頁完善（錨點大綱/圖片預覽/影片/附件/響應式） | ✅ 已完成 |
| M9 | 生產部署（Docker prod / Nginx + Gunicorn + systemd + 備份） | ✅ 已完成 |

## 常用命令

### Docker 開發環境

```bash
docker compose logs -f backend          # 查看後端日誌
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py makemigrations
docker compose exec backend python manage.py shell
docker compose down                     # 停止（保留資料卷）
docker compose down -v                  # 停止並清空資料
docker compose up -d --build            # 重新建構並啟動
```

### Docker 生產環境

```bash
docker compose -f docker-compose.prod.yml logs -f         # 查看所有日誌
docker compose -f docker-compose.prod.yml exec backend bash  # 進入後端容器
docker compose -f docker-compose.prod.yml restart backend    # 重啟後端
```

### Django 管理

```bash
# 資料庫遷移
python manage.py makemigrations
python manage.py migrate

# 除錯
python manage.py shell
python manage.py dbshell

# 測試
python manage.py test
```

### 前端

```bash
cd frontend
npm install              # 安裝依賴
npm run dev              # 開發模式（熱重載）
npm run build            # 生產建構
npm run preview          # 預覽建構結果
```

## License

[MIT](LICENSE) © 2024 Loyu
