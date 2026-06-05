<div align="center">
  <h1>🤖 BlueAgent</h1>
  <p><strong>开箱即用、自我进化的 LLM 智能体框架，具备自主决策与技能迭代能力</strong></p>

  <p>
    <a href="#核心特性">核心特性</a> •
    <a href="#技术栈">技术栈</a> •
    <a href="#快速开始">快速开始</a> •
    <a href="#环境配置">环境配置</a> •
    <a href="#参与贡献">参与贡献</a>
  </p>

  <p>
    <a href="README.md">English</a> | <b>中文</b>
  </p>
</div>

---

**BlueAgent** 是一个基于 Vue 3 和 FastAPI 构建的全栈开源 AI Agent（智能体）框架。它提供优雅的聊天界面、异步任务处理引擎以及动态的“技能编辑器”，让你能够随时随地扩展智能体的能力。本项目全面兼容类 Anthropic API 格式，并可无缝接入各种大型语言模型（LLM）。

## ✨ 核心特性

- **自我进化与技能迭代**：智能体具备独特的自我编写、调试和迭代 Skill 的能力，能够实现能力的持续自我进化。
- **自主决策**：内置智能路由，智能体可自主决策并调用最佳 Skill 组合来解决复杂问题，全程无需人工干预。
- **开箱即用 (Out-of-the-box)**：零繁琐配置，通过 Docker 一键部署即可立即获得全栈、生产就绪的 AI 助手。
- **现代化的响应式 UI**：基于 Vue 3 精心打造的响应式聊天界面，支持毛玻璃效果、Markdown 渲染与流畅的微动画交互。
- **异步任务架构**：耗时较长的 LLM 生成任务均在后台异步执行。即使你刷新或离开页面，再次返回时也能自动恢复任务状态和加载动画！
- **动态技能编辑器 (Skill Editor)**：无需修改底层代码，即可直接在可视化界面中为你的智能体定义、开关和测试新函数（技能）。
- **文件上传支持**：支持直接在对话中上传文件、图片或文档，为智能体提供更丰富的上下文信息。
- **轻量级且可靠的存储**：默认使用 SQLite 数据库，实现对话记录、技能配置及后台任务状态的持久化。
- **Docker 支持**：内置 `docker-compose` 和快捷的 `Makefile` 指令，支持一键构建与部署。

## 📸 界面预览

![创建/编辑技能](assets/create_skill.png)
![技能列表展示](assets/skill.png)

## 🛠️ 技术栈

**前端 (Frontend)**
- **Vue 3 & Vite**：极速的本地开发体验和经过优化的生产构建。
- **原生 CSS**：整洁的自定义样式库，支持现代 CSS 变量和主题管理。
- **Axios & Vue Router**：稳健的网络请求与路由状态管理。

**后端 (Backend)**
- **Python 3.11+ & FastAPI**：高性能的异步 Web 框架。
- **SQLAlchemy 2.0**：现代 Python ORM 框架。
- **LangChain / LangGraph**：负责智能体逻辑、技能调度与 LLM 编排。
- **SQLite**：零配置的轻量级数据库。

## 🚀 快速开始

### 环境要求

你可以通过 Docker（推荐）或本地原生环境运行 BlueAgent。
- **Docker**：需要安装 Docker 和 Docker Compose
- **原生部署**：需要 Node.js 22+ 和 Python 3.11+
- **Make**：用于执行项目中提供的快捷命令

### 🐳 使用 Docker 运行（推荐）

1. **克隆项目**
   ```bash
   git clone https://github.com/your-username/blueagent.git
   cd blueagent
   ```

2. **配置环境变量**
   在 `backend/` 目录下复制配置模板并重命名为 `.env`：
   ```bash
   cp backend/.env.example backend/.env
   ```
   *根据需要编辑 `backend/.env`，填入你的 LLM API 密钥（参考[环境配置](#环境配置)）。*

3. **构建并启动**
   ```bash
   make build
   make up
   ```
   
4. **访问应用**
   - Web 界面：`http://localhost:8080`
   - API 文档：`http://localhost:8000/docs`

**常用 Docker 指令：**
- `make logs` - 查看容器运行日志
- `make ps` - 列出正在运行的容器
- `make down` - 停止服务
- `make clean` - 停止并删除容器，**并清除数据库数据卷**。

### 💻 本地原生开发（不使用 Docker）

**1. 启动后端**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows 下请使用: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
*或者使用快捷命令：`make dev-backend`*

**2. 启动前端**
```bash
cd frontend
npm install
npm run dev
```
*或者使用快捷命令：`make dev-frontend`*

前端界面将在 `http://localhost:5173`（或 Vite 分配的其他端口）启动。

## ⚙️ 环境配置

后端通过环境变量进行配置。请将以下变量添加至 `backend/.env` 文件中：

```env
# 配置示例
ANTHROPIC_API_KEY="your_api_key_here"
ANTHROPIC_BASE_URL="https://api.siliconflow.cn/"  # 可选：自定义接口基础地址
ANTHROPIC_MODEL="Pro/zai-org/GLM-5.1"             # 可选：使用的模型名称
```

在通过 Docker 构建前端时，默认将使用 `VITE_API_BASE=/api`，以便 Nginx 能够无缝将前端的 API 请求代理到后端容器。

## 🤝 参与贡献

开源社区正是因为有了大家的参与才变得如此充满活力、鼓舞人心。**非常欢迎**你为本项目做出任何形式的贡献！

1. Fork 本仓库
2. 创建你的特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交你的更改 (`git commit -m 'Add some AmazingFeature'`)
4. 将分支推送到远程仓库 (`git push origin feature/AmazingFeature`)
5. 开启一个 Pull Request (PR)

请确保在提交时遵循项目原有的代码风格，并在适用的情况下更新相应的测试！

## 📜 许可证

本项目基于 MIT 许可证开源。查看 `LICENSE` 文件了解更多信息。

---
*用 ❤️ 为开源 AI 社区构建。*
