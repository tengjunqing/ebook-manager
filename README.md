# 电子书管理系统

基于 FastAPI + Vue 3 的电子书管理与阅读系统。

## 功能特性

- **多格式支持**：EPUB、PDF、MOBI、TXT
- **在线阅读**：EPUB（epub.js）、PDF（pdf.js）、TXT 内置阅读器
- **自动元数据**：上传 EPUB 自动提取标题、作者等信息
- **联网获取元数据**：OpenLibrary + Google Books 双源搜索
- **封面管理**：自动提取 EPUB 封面，联网下载封面
- **标签系统**：灵活的标签分类管理
- **阅读进度**：保存阅读位置和百分比
- **文件管理**：上传、下载、删除电子书

## 技术栈

- 后端：Python / FastAPI / SQLAlchemy / Pydantic / httpx
- 前端：Vue 3 / Axios / epub.js / pdf.js
- 数据库：SQLite

## 快速开始

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

访问 http://127.0.0.1:8000 即可使用。

## API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /books/ | 获取书籍列表（支持 keyword/tag 参数） |
| POST | /books/upload | 上传电子书文件 |
| GET | /books/{id} | 获取书籍详情 |
| PUT | /books/{id} | 更新书籍信息 |
| DELETE | /books/{id} | 删除书籍 |
| GET | /books/{id}/download | 下载书籍文件 |
| POST | /books/{id}/tags | 添加标签 |
| DELETE | /books/{id}/tags/{name} | 移除标签 |
| GET | /books/tags/list | 获取所有标签 |
| GET | /books/search/metadata | 联网搜索元数据 |
| POST | /books/metadata/{source}/{source_id} | 应用元数据到书籍 |
| GET | /reading/progress/{book_id} | 获取阅读进度 |
| POST | /reading/progress | 保存阅读进度 |

## 项目结构

```
ebook-manager/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # 入口 + 静态文件挂载
│   │   ├── database.py       # 数据库配置
│   │   ├── models.py         # 数据模型
│   │   ├── schemas.py        # Pydantic 模式
│   │   ├── crud.py           # 数据库操作
│   │   ├── routers/
│   │   │   ├── books.py      # 书籍 + 元数据 API
│   │   │   └── reading.py    # 阅读进度 API
│   │   └── services/
│   │       ├── metadata_fetcher.py  # OpenLibrary + Google Books
│   │       └── ebook_parser.py      # EPUB 元数据/封面提取
│   ├── uploads/              # 上传文件存储
│   ├── covers/               # 封面图片存储
│   └── requirements.txt
└── frontend/
    ├── index.html
    ├── style.css
    └── app.js
```