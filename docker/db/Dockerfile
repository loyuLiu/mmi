FROM postgres:16

LABEL maintainer="eRSManual"

# 安装编译依赖并编译 pg_jieba（含 cppjieba 子模块，提供中文分词）
RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        ca-certificates \
        git \
        make \
        gcc \
        g++ \
        postgresql-server-dev-16 \
    ; \
    git clone --depth 1 https://github.com/jaiminpan/pg_jieba.git /tmp/pg_jieba; \
    cd /tmp/pg_jieba && git submodule update --init --recursive; \
    make USE_PGXS=1 && make USE_PGXS=1 install; \
    rm -rf /tmp/pg_jieba; \
    apt-get purge -y --auto-remove git make gcc g++ postgresql-server-dev-16; \
    rm -rf /var/lib/apt/lists/*
