# 构建阶段：按 uv.lock 安装运行依赖
FROM ghcr.io/astral-sh/uv:0.8.6-python3.12-bookworm-slim AS builder

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# 先复制依赖清单，依赖不变时可复用缓存层
COPY pyproject.toml uv.lock README.md ./
COPY backend ./backend
COPY migrations ./migrations

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# 运行阶段：复用同一 uv 镜像作基础（运行期只用其中的 Python），只带虚拟环境、代码与迁移脚本
FROM ghcr.io/astral-sh/uv:0.8.6-python3.12-bookworm-slim AS runtime

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/backend /app/backend
COPY --from=builder /app/migrations /app/migrations
COPY --from=builder /app/pyproject.toml /app/pyproject.toml

RUN groupadd --system app \
    && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app \
    && chown -R app:app /app
USER app

EXPOSE 8000

CMD ["fastapi", "run", "--host", "0.0.0.0", "--port", "8000"]
