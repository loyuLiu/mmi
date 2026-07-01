-- 数据库初始化脚本（容器首次启动时执行）
-- 启用 pg_trgm：三元组模糊搜索（支持中文关键字子串匹配 + 相似度排序）

CREATE EXTENSION IF NOT EXISTS pg_trgm;
