# ===== Stage 1: 構建前端 =====
FROM node:22-bookworm-slim AS fe
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ===== Stage 2: Nginx 服務前端 + 反代後端 =====
FROM nginx:stable
LABEL description="eRSManual web (nginx + frontend dist)"
COPY nginx/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=fe /app/dist /usr/share/nginx/html
EXPOSE 80
