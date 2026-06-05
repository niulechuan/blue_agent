<div align="center">
  <h1>🤖 BlueAgent</h1>
  <p><strong>An Out-of-the-Box, Self-Evolving LLM Agent Framework with Autonomous Skill Decision and Iteration</strong></p>

  <p>
    <a href="#features">Features</a> •
    <a href="#tech-stack">Tech Stack</a> •
    <a href="#getting-started">Getting Started</a> •
    <a href="#configuration">Configuration</a> •
    <a href="#contributing">Contributing</a>
  </p>

  <p>
    <b>English</b> | <a href="README_zh.md">中文</a>
  </p>
</div>

---

**BlueAgent** is a full-stack, open-source AI Agent framework built with Vue 3 and FastAPI. It provides an elegant chat interface, an asynchronous task-processing engine, and a dynamic "Skill Editor" that allows you to expand the Agent's capabilities on the fly. It is fully compatible with Anthropic-like APIs and can connect to a variety of large language models (LLMs).

## ✨ Features

- **Self-Evolving & Skill Iteration**: The agent possesses the unique ability to self-write, debug, and iterate on its own skills, enabling continuous self-evolution.
- **Autonomous Decision Making**: Built-in intelligent orchestration allows the agent to autonomously decide and use the optimal skills to solve complex problems without human intervention.
- **Out-of-the-Box Ready**: Zero complex configuration. Deploy effortlessly and instantly get a full-stack, production-ready AI assistant.
- **Modern & Responsive UI**: A beautifully crafted, responsive chat interface built with Vue 3, featuring glassmorphism elements, markdown rendering, and micro-animations.
- **Asynchronous Task Architecture**: Long-running LLM generation tasks operate asynchronously in the background. Navigate away or refresh the page—ongoing tasks will automatically restore their state and loading animations upon return!
- **Dynamic Skill Editor**: Visually define and toggle new functions for your agent directly from the UI without touching the core codebase.
- **File Uploads**: Seamlessly upload files, images, or documents to provide rich context to your conversational agent.
- **Docker-Ready**: Comes with a fully containerized `docker-compose` setup and a `Makefile` for one-click deployment.

## 📸 Screenshots

![Create/Edit Skill](assets/create_skill.png)
![Skill Overview](assets/skill.png)

## 🛠️ Tech Stack

**Frontend**
- **Vue 3 & Vite**: Lightning-fast local development and optimized production builds.
- **Vanilla CSS**: Clean, custom styling with modern variables and themes.
- **Axios & Vue Router**: robust state and routing management.

**Backend**
- **Python 3.11+ & FastAPI**: High-performance, asynchronous web framework.
- **SQLAlchemy 2.0**: Next-generation ORM for Python.
- **LangChain / LangGraph**: Handles agent logic, skill execution, and LLM orchestration.
- **SQLite**: Zero-configuration, lightweight database.

## 🚀 Getting Started

### Prerequisites

You can run BlueAgent either via Docker (recommended) or natively.
- **Docker**: Docker and Docker Compose
- **Native**: Node.js 22+ and Python 3.11+
- **Make**: To use the provided Makefile shortcuts

### 🐳 Run with Docker (Recommended)

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-username/blueagent.git
   cd blueagent
   ```

2. **Configure Environment Variables**
   Create a `.env` file in the `backend/` directory based on the example:
   ```bash
   cp backend/.env.example backend/.env
   ```
   *Edit `backend/.env` with your LLM API keys (see [Configuration](#configuration)).*

3. **Build and Start**
   ```bash
   make build
   make up
   ```
   
4. **Access the application**
   - Web UI: `http://localhost:8080`
   - API Docs: `http://localhost:8000/docs`

**Useful Docker Commands:**
- `make logs` - View container logs
- `make ps` - List running containers
- `make down` - Stop the application
- `make clean` - Stop and remove containers, and **wipe the database volume**.

### 💻 Local Development (Without Docker)

**1. Start the Backend**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```
*Or use the shortcut: `make dev-backend`*

**2. Start the Frontend**
```bash
cd frontend
npm install
npm run dev
```
*Or use the shortcut: `make dev-frontend`*

The frontend will be available at `http://localhost:5173` (or similar Vite port).

## ⚙️ Configuration

The backend is configured via environment variables. Add them to `backend/.env`:

```env
# Example Configuration
ANTHROPIC_API_KEY="your_api_key_here"
ANTHROPIC_BASE_URL="https://api.siliconflow.cn/"  # Optional: custom base URL
ANTHROPIC_MODEL="Pro/zai-org/GLM-5.1"             # Optional: model to use
```

When building the frontend via Docker, `VITE_API_BASE=/api` is used by default so that Nginx routes API traffic to the backend seamlessly.

## 🤝 Contributing

Contributions are what make the open source community such an amazing place to learn, inspire, and create. Any contributions you make are **greatly appreciated**.

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

Please make sure to update tests as appropriate and follow the existing coding style!

## 📜 License

Distributed under the MIT License. See `LICENSE` for more information.

---
*Built with ❤️ for the open-source AI community.*
