# 开发指南

本仓库在最佳实践文档之外，还包含一个可运行的参考实现（`backend/`）。

## 环境准备

```shell
uv sync --extra dev
copy .env.example .env   # Windows；macOS/Linux 用 cp
```

要求 Python >= 3.11（`uv sync` 会依据 `.python-version` 自动准备）。

## 运行

```shell
uv run tortoise migrate          # 建表（tortoise 迁移是 schema 的唯一来源）
uv run uvicorn backend.main:app --reload
```

- 交互式文档：<http://127.0.0.1:8000/docs>
- OpenAPI：<http://127.0.0.1:8000/openapi.json>
- 健康检查：<http://127.0.0.1:8000/health>

> `AUTO_CREATE_TABLES` 默认为 `false`。让 lifespan 用 `generate_schemas` 建表会与迁移冲突——
> 表已存在时 `tortoise migrate` 会报 `table already exists`。

## 数据库迁移

Tortoise ORM 1.x 自带迁移 CLI（`tortoise`），配置在 `pyproject.toml` 的
`[tool.tortoise]`（`tortoise_orm` 指向 `backend.database.TORTOISE_ORM`），
迁移脚本位于 `backend/migrations/`。

```shell
uv run tortoise makemigrations   # 依据模型变更生成迁移脚本
uv run tortoise migrate          # 应用所有未执行的迁移
uv run tortoise downgrade -1     # 回滚上一次迁移
uv run tortoise history          # 查看已应用的迁移
```

切换到 PostgreSQL 只需修改 `.env` 中的 `DATABASE_URL`：

```
DATABASE_URL=postgres://user:pass@localhost:5432/appdb
```

## Docker 构建与部署

镜像基于 `uv.lock` 安装依赖，以非 root 用户运行；Compose 编排 PostgreSQL、
一次性迁移任务和 API。`backend/migrations/` 是 schema 的唯一来源，容器启动时不自动建表。

```shell
copy .env.docker.example .env.docker   # macOS/Linux 用 cp
# 填写 .env.docker 中的密码与两个 JWT 密钥（各至少 32 字节），留空时 Compose 会拒绝启动
docker compose --env-file .env.docker up -d --build
```

部署变量使用独立的 `DEPLOY_*` 前缀，避免与本地开发的 `.env` 冲突：包含本地 `.env` 时
仍必须显式提供 JWT 密钥，因此不会把开发占位密钥带进生产容器。

- API：<http://localhost:8000>；健康检查：`/health`、`/ready`
- 生产环境 `ENVIRONMENT=production`，不暴露 `/docs` 与 `/openapi.json`
- 查看状态与日志：`docker compose ps`、`docker compose logs -f api`
- 更新代码后重建：`docker compose --env-file .env.docker up -d --build`
- 停止并删除数据卷：`docker compose --env-file .env.docker down -v`（`down` 不加 `-v` 会保留数据）

> `AUTH_SECURE_COOKIES=true` 面向 HTTPS；本地用 HTTP 调试时可改为 `false`。
> 数据库密码请使用 URL 安全字符，特殊字符需百分号编码。

## 认证：FastAPI 内置 OAuth2

登录使用 FastAPI 自带的 OAuth2 password flow，无需任何第三方 OAuth 库：

- `backend/auth/dependencies.py` — `OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login/swagger")`
- `backend/auth/router.py` — `OAuth2PasswordRequestForm`（`username` + `password`，表单编码）

打开 <http://127.0.0.1:8000/docs>，点右上角 **Authorize** 按钮即可用账号密码登录，
之后所有受保护端点都会自动带上 `Authorization: Bearer <access_token>`。

命令行调用：

```shell
curl -X POST http://127.0.0.1:8000/api/v1/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=password&username=alice@example.com&password=sup3r-s3cret&scope="
```

`username` 字段同时接受**邮箱**或**用户名**。

刷新令牌走 OAuth2 `refresh_token` grant（FastAPI 未内置该 form 类，这里用
`Form` 实现等价语义），令牌来源优先取 `refresh_token` Cookie，其次取表单字段：

```shell
curl -X POST http://127.0.0.1:8000/api/v1/auth/refresh \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "grant_type=refresh_token&refresh_token=<refresh_token>"
```

| 端点 | 载荷形式 |
| --- | --- |
| `POST /api/v1/auth/signup` | JSON body |
| `POST /api/v1/auth/login` | OAuth2 password form |
| `POST /api/v1/auth/login/swagger` | OAuth2 password form（Swagger UI 专用，顶层返回 token） |
| `POST /api/v1/auth/refresh` | OAuth2 refresh_token form（或 Cookie） |

## 分页

分页基于 [`fastapi-pagination`](https://github.com/allmissive/fastapi-pagination)，横切关注点
不归属任何单一领域，因此适配层放在全局模块 `backend/pagination.py`；
配置项（`DEFAULT_PAGE_SIZE` / `MAX_PAGE_SIZE`）也在全局 `backend/config.py` 中。

提供两种风格，端点按需选择，默认 Page-Based；两者的条数上限约束一致
（超过 `MAX_PAGE_SIZE` 截断而非报错）：

| 风格 | 依赖 | 查询参数 | 响应信封 |
| --- | --- | --- | --- |
| Page-Based（默认） | `Pagination` | `page` / `page_size` | `items` / `total` / `page` / `page_size` / `pages` |
| Limit-Offset | `LimitOffsetPagination` | `limit` / `offset` | `items` / `total` / `limit` / `offset` |

```python
from fastapi_pagination import create_page

from backend.pagination import PaginatedResponse, Pagination


@router.get("", summary="Page-Based（默认）")
async def index(params: Pagination) -> ResponseSchemaModel[PaginatedResponse[PostSummary]]:
    rows, total = await PostService.list_posts(params=params)
    return create_page(rows, total=total, params=params)


@router.get("/stream", summary="Limit-Offset 风格")
async def stream(
    params: LimitOffsetPagination,
) -> ResponseSchemaModel[LimitOffsetResponse[PostSummary]]:
    rows, total = await PostService.list_posts(params=params)
    return create_page(rows, total=total, params=params)
```

- `page` 从 1 开始，`page_size` / `limit` 省略时取 `DEFAULT_PAGE_SIZE`
- `create_page` 会依据 ``params`` 关联的响应类自动产出对应信封，端点代码无需区分
- 行数已在 SQL 侧 `count` + `offset`/`limit` 完成时用 `create_page(rows, total=total, params=params)`，
  不要把已分页的列表再交给 `paginate()`（会二次切片）

## 目录结构

```
backend/
├── apps/            # 领域包收拢于此，聚合路由在 apps/router.py
│   ├── auth/        # 认证领域：JWT、密码哈希、令牌轮换
│   │   ├── router.py    # HTTP 端点
│   │   ├── schemas.py   # Pydantic 模型
│   │   ├── models.py    # Tortoise ORM 模型
│   │   ├── service.py   # 业务逻辑
│   │   ├── dependencies.py  # 依赖（CurrentUser / OwnedPost）
│   │   ├── config.py    # 领域配置（env 前缀 AUTH_）
│   │   ├── constants.py # 常量与错误码
│   │   ├── exceptions.py# 领域异常
│   │   └── utils.py     # 纯工具函数
│   ├── posts/       # 帖子领域：CRUD、分页、所有权校验
│   └── router.py    # 聚合各领域 router 供 main 统一挂载
├── migrations/      # Tortoise 原生迁移（tortoise CLI 生成）
│   └── 0001_initial.py
├── config.py        # 全局配置
├── common/response/ # 统一响应信封（ResponseBase）与响应码
├── pagination.py    # 全局分页：fastapi-pagination 适配层
├── models.py        # 共享 ORM 基类与 mixin
├── database.py      # TORTOISE_ORM 配置（连接 + 应用注册）
├── exceptions.py    # 全局异常与错误响应格式
└── main.py          # 应用装配、lifespan、路由注册

tests/               # 测试目录镜像 backend/apps/ 的领域划分
├── conftest.py      # 共享 fixtures（内存库、HTTP client、注册 helper）
├── auth/            # ↔ backend/apps/auth/
│   └── test_auth.py
├── posts/           # ↔ backend/apps/posts/
│   └── test_posts.py
├── pagination/      # ↔ backend/pagination.py（全局模块）
│   └── test_pagination.py
└── test_health.py   # ↔ backend/main.py 的运维端点
```

跨领域引用一律使用模块名导入：

```python
from backend.auth import service as auth_service
from backend.posts.constants import ErrorCode as PostsErrorCode
```

## API 一览

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/v1/auth/signup` | 注册（JSON），返回令牌对 |
| POST | `/api/v1/auth/login` | OAuth2 password form 登录，返回令牌对 |
| POST | `/api/v1/auth/login/swagger` | Swagger UI Authorize 专用登录（顶层 OAuth2 格式，不包信封） |
| POST | `/api/v1/auth/refresh` | OAuth2 refresh_token grant 轮换令牌 |
| GET | `/api/v1/auth/me` | 当前用户 |
| POST | `/api/v1/auth/logout` | 清除刷新 Cookie |
| POST | `/api/v1/posts` | 创建帖子（需认证） |
| GET | `/api/v1/posts` | 分页列表，可按 `status` 过滤 |
| GET | `/api/v1/posts/mine` | 当前用户的帖子 |
| GET | `/api/v1/posts/{id}` | 帖子详情 |
| PATCH | `/api/v1/posts/{id}` | 更新（仅作者） |
| DELETE | `/api/v1/posts/{id}` | 删除（仅作者） |
| POST | `/api/v1/posts/{id}/views` | 浏览计数 +1 |
| GET | `/health` `/ready` | 运维探针 |

## 管理员引导

首次启动时按环境变量自动创建管理员账户（`AuthService.ensure_admin()`，
在 lifespan 内 ORM 就绪后调用）：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `AUTH_INIT_ADMIN_EMAIL` | 空 | 管理员邮箱；不配置则完全跳过引导 |
| `AUTH_INIT_ADMIN_USERNAME` | `admin` | 管理员用户名 |
| `AUTH_INIT_ADMIN_PASSWORD` | `admin` | 管理员口令；**生产环境必须覆盖**（≥8 位，显式置空则跳过引导） |

行为约束：幂等——账户已存在（邮箱或用户名被占用）时跳过，不劫持已有账户；
口令以 bcrypt 哈希存储，明文不出现在日志或数据库中。

## 统一响应信封

所有接口（成功与错误，含 FastAPI 自身的 422 校验错误）统一使用
`backend/common/response/response_schema.py` 的信封 `{code, msg, data}`：

```json
// 成功（HTTP 201 时信封 code 仍为 200，表示业务成功）
{"code": 200, "msg": "response.success", "data": {"title": "Hello"}}

// 错误（信封 code 与 HTTP 状态码一致，data 携带详情或为 null；HTTP 404）
{"code": 404, "msg": "That post does not exist.", "data": null}
```

- 路由层通过 `response_base.success(data=...)` 构造成功响应；
  返回类型注解使用 `ResponseSchemaModel[...]` / `ResponseModel`，同时作为 OpenAPI 文档
- 错误由 `AppError` 异常与全局处理器统一转为信封；应用默认响应类为
  `MsgSpecJSONResponse`（msgspec 高性能序列化）
- 204 响应（删除文章）无响应体，不包信封

## 测试与代码质量

```shell
uv run pytest -q
uv run ruff check backend tests
uv run ruff format backend tests
```

测试使用真实的 SQLite 内存库（`tests/conftest.py` 中的 `Tortoise.init` +
`generate_schemas`），不 mock ORM。

测试目录与 `backend/` 的领域划分一一对应：领域代码在 `backend/auth/`，对应测试就在 `tests/auth/`；
全局模块 `backend/pagination.py` 的测试放在 `tests/pagination/`；根级运维端点（`backend/main.py`）
的测试留在 `tests/` 根目录。新增领域时，同时新建 `tests/<domain>/` 目录。
