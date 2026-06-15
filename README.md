# BookStack Sync

BookStack API 数据同步模块 — 拉取 BookStack 知识库内容，解析并切分为适合向量化的语义片段（chunk），支持增量同步。

## 功能

- **API 认证集成** — 通过 BookStack API Token 认证，访问 `/api/books`、`/api/shelves`、`/api/chapters`、`/api/pages` 等接口
- **内容拉取与解析** — 递归拉取所有书籍 → 章节 → 页面，解析 HTML 为 Markdown 纯文本
- **Chunk 切分** — 按标题层级（h1/h2/h3）切分为语义片段，每 chunk 控制在 512-1024 tokens，保留父子层级关系
- **增量同步** — 记录每页 `updated_at`，只拉取变更页面；支持全量重建模式
- **JSON 输出** — 输出 `{id, book_id, chapter_id, title, content, url, updated_at, hierarchy}`，支持 stdout 或文件写入

## 安装

```bash
pip install -e .
```

依赖: `requests>=2.28`, `beautifulsoup4>=4.11`

## 配置

创建配置文件 `bookstack_config.toml`（参见 `bookstack_config.toml.example`）:

```toml
[bookstack]
base_url = "https://bookstack.example.com"
token_id = "your-api-token-id"
token_secret = "your-api-token-secret"

[sync]
mode = "incremental"
output_dir = "./output"
chunk_size = 512
chunk_overlap = 64
state_file = "./sync_state.json"
```

支持 TOML 和 YAML 格式。

## 使用

```bash
# 全量同步
bookstack-sync --mode full -o output.json

# 增量同步（默认）
bookstack-sync

# 指定配置文件
bookstack-sync -c /path/to/config.toml

# 通过 sync.sh 入口
./sync.sh --mode full -o output.json
```

## 项目结构

```
bookstack_sync/
  __init__.py    # 包入口
  models.py      # 数据模型（Book, Chapter, Page, Chunk, SyncState）
  config.py      # 配置加载（TOML/YAML）
  client.py      # BookStack API 客户端
  parser.py      # HTML → Markdown 解析器
  chunker.py     # 语义分块引擎
  sync.py        # 同步引擎（全量/增量）
  cli.py         # 命令行入口
tests/
  test_chunker.py
  test_config.py
  test_parser.py
pyproject.toml
sync.sh
bookstack_config.toml.example
```

## 输出格式

```json
[
  {
    "id": "uuid",
    "book_id": 1,
    "chapter_id": 2,
    "page_id": 3,
    "title": "小节标题",
    "content": "Markdown 内容...",
    "url": "https://...",
    "updated_at": "2024-01-01T00:00:00",
    "hierarchy": ["Book Name", "Chapter Name", "Page Name"]
  }
]
```

## 测试

```bash
pytest tests/
```
