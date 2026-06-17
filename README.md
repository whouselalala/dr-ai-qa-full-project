# DR AI QA Full Project

基于 LangChain 和 DeepSeek API 的糖尿病视网膜病变（DR）RAG 问答、分割结果解释与辅助报告生成系统。

本项目面向 DR 多病灶分割结果展示场景，使用本地 Markdown 知识库构建向量检索库，并结合 DeepSeek 大模型生成自然语言问答、病灶解释和报告文本。项目仅用于学习、参赛展示和辅助分析，不能替代医生临床诊断。

## 技术栈

- 后端：Flask
- 前端：HTML / CSS / JavaScript
- RAG 框架：LangChain
- 大模型 API：DeepSeek API
- 向量数据库：ChromaDB
- Embedding：HuggingFace sentence-transformers
- 知识库：Markdown 文档
- 环境配置：python-dotenv

## 主要功能

- 演示账号登录与退出登录
- 患者基础信息填写
- EX、HE、MA、SE 四类 DR 病灶分割结果模拟
- 基于本地知识库的 RAG 问答
- 基于 DeepSeek API 的分割结果解释
- DR 辅助报告文本生成
- 本地 ChromaDB 向量库自动构建和重建
- 健康检查、问答、解释、报告生成等 API 接口

## 项目结构

```text
dr-ai-qa-full-project/
├─ app/
│  ├─ __init__.py
│  ├─ config.py
│  ├─ rag_engine.py
│  └─ routes.py
├─ knowledge_base/
│  ├─ 01_dr_basic.md
│  ├─ 02_lesion_types.md
│  ├─ 03_system_usage.md
│  └─ 04_report_template.md
├─ scripts/
│  └─ build_vector_db.py
├─ static/
│  ├─ css/
│  │  └─ style.css
│  └─ js/
│     └─ main.js
├─ templates/
│  └─ index.html
├─ outputs/
│  └─ .gitkeep
├─ vector_db/
│  └─ .gitkeep
├─ .env.example
├─ .gitignore
├─ README.md
├─ requirements.txt
├─ run.py
└─ run_windows.bat
```

## 安装依赖方法

建议使用 Python 3.10 或兼容版本。

使用 conda 创建环境：

```bash
conda create -n dr_rag python=3.10 -y
conda activate dr_rag
```

安装项目依赖：

```bash
pip install -r requirements.txt
```

如果依赖下载较慢，可以使用清华源：

```bash
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
```

## 运行方法

1. 复制环境变量示例文件。

Windows PowerShell：

```powershell
copy .env.example .env
```

macOS / Linux：

```bash
cp .env.example .env
```

2. 打开 `.env`，填写 DeepSeek API Key。

```text
DEEPSEEK_API_KEY=sk-你的真实Key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash
```

如果账号暂不支持 `deepseek-v4-flash`，可以临时改为：

```text
DEEPSEEK_MODEL=deepseek-chat
```

3. 构建知识库向量数据库。

项目首次启动时会自动构建向量库，也可以手动执行：

```bash
python scripts/build_vector_db.py
```

首次构建会下载 Embedding 模型 `BAAI/bge-small-zh-v1.5`，需要联网。

4. 启动项目。

```bash
python run.py
```

5. 浏览器访问：

```text
http://127.0.0.1:5001
```

## 默认登录账号和密码

```text
账号：admin
密码：123456
```

也可以使用：

```text
账号：doctor
密码：123456
```

代码中还保留了演示账号：

```text
账号：student
密码：123456
```

## 常用接口

健康检查：

```text
GET /api/health
```

知识库问答：

```text
POST /api/ask
```

分割结果解释：

```text
POST /api/explain-result
```

生成报告：

```text
POST /api/generate-report
```

重建知识库：

```text
POST /api/rebuild-kb
```

## 注意事项

- 不要把 `.env`、真实 API Key、token、个人隐私文件或密码配置文件上传到 GitHub。
- `.env.example` 只保留示例配置，不要写入真实密钥。
- `outputs/` 用于保存临时生成的报告文件，仓库只保留 `.gitkeep`。
- `vector_db/` 是本地 ChromaDB 向量库缓存，仓库只保留 `.gitkeep`。
- `__pycache__/`、`*.pyc`、虚拟环境目录和 IDE 配置文件不应上传。
- 本项目仅用于辅助分析、教学和参赛展示，不作为临床诊断依据。
