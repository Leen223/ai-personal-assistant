# AI Personal Assistant Agent

A personal AI assistant you talk to in natural language. It creates and
tracks your tasks, remembers what you ask it to save, summarizes your day,
and shows everything in a dashboard. The UI and chat commands are in Arabic
(English commands work too).

## Tech stack

| Technology | Role |
|---|---|
| React.js + Vite | Frontend and dashboard |
| Python + FastAPI | Backend and REST API |
| LangGraph | Agent workflow: understand intent → run tool → reply |
| OpenAI API | Natural-language understanding and free-form replies |
| PostgreSQL | Users, tasks, memories, and messages |
| Docker Compose | One-command local stack |

## Architecture

```text
Browser (React :5173)
    │  HTTP / JSON
    ▼
FastAPI (:8000) ──► LangGraph Agent
    │                  ├─ Understand intent
    │                  ├─ Run a tool: task / memory / recall / summary
    │                  └─ Free-form chat ──► OpenAI API
    ▼
PostgreSQL (users, tasks, memories, messages)
```

**Key design decision:** task and memory commands run through deterministic
rules inside the agent, so the model can never claim it saved something it
didn't. The LLM is used for free-form conversation, with your saved
memories passed in as context. Without an OpenAI key the whole app still
runs in a rule-based demo mode, so you can develop at zero cost.

## Features

- Chat with the agent in Arabic or English
- Create tasks with due dates and priorities parsed from your words
  ("tomorrow", "urgent", "بكرة", "عاجل")
- Daily summary: overdue, due today, and high-priority tasks in one reply
- Long-term memory: save facts and recall them later
- Dashboard with task list, memories, and stats (due today / overdue)
- Optional access-token protection for public deployments

## Run with Docker (PostgreSQL)

```powershell
cd ai-personal-assistant
Copy-Item .env.example .env   # add your OpenAI key to .env if you have one
docker compose up --build
```

Then open http://localhost:5173 — API docs at http://localhost:8000/docs

## Run without Docker (local SQLite)

Terminal 1 — backend:

```powershell
cd ai-personal-assistant\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Terminal 2 — frontend:

```powershell
cd ai-personal-assistant\frontend
npm install
npm run dev
```

Then open http://localhost:5173

## Try these chat commands

- `ذكرني بمراجعة كود الأسبوع الأول` — create a task
- `ذكرني بتسليم التقرير بكرة، عاجل` — due date + priority from your words
- `مهامي` — list open tasks
- `ملخص يومي` — daily summary
- `أنجزت مراجعة كود الأسبوع الأول` — complete a task
- `تذكر أني أتعلم Go والحوسبة السحابية` — save a memory
- `وش تتذكر؟` — recall memories
- Any free-form question — answered via OpenAI when a key is configured,
  using your memories as context

## API

| Endpoint | Description |
|---|---|
| `GET /health` | Health check |
| `POST /chat` | Send a message to the agent |
| `GET /tasks` · `POST /tasks` | List / create tasks |
| `PATCH /tasks/{id}/toggle` | Complete or reopen a task |
| `GET /memories` | List saved memories |
| `GET /stats` | Dashboard statistics |

## Deployment

The repo ships a Render Blueprint (`render.yaml`) that provisions the
backend (Docker), PostgreSQL, and the static frontend in one step.
See [DEPLOY.md](DEPLOY.md) for the walkthrough. Set `APP_ACCESS_TOKEN`
in production: the API then requires that token, and the frontend asks
for it once and stores it in the browser.

## Security

- The OpenAI key lives only in the backend (`.env`) and never reaches the browser
- `.env` is gitignored — never commit it
- The PostgreSQL password in `docker-compose.yml` is for local development only
- Public deployments are protected by `APP_ACCESS_TOKEN` until real
  per-user authentication lands

## Roadmap

1. **Now (MVP):** chat, tasks with due dates/priorities, memory, dashboard, single demo user
2. **Authentication:** JWT login, per-user tasks and memories
3. **More tools:** calendar, email, web search, scheduled reminders
4. **Semantic memory:** embeddings and retrieval instead of the latest 10 memories
5. **Model-driven tool calling** inside LangGraph, with confirmation before sensitive actions
6. **Deployment:** Render Blueprint included; budget alerts before scaling up
