FROM node:22-bookworm-slim

WORKDIR /app

# 仅复制依赖描述，利用缓存层
COPY package.json package-lock.json* ./

EXPOSE 5173

# 依赖安装与 dev 启动由 docker-compose command 执行（保证挂载卷生效）
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
