import os
from datetime import date

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

load_dotenv()

from .agent import run_agent  # noqa: E402
from .database import Base, SessionLocal, engine, get_db  # noqa: E402
from .models import MemoryItem, Message, Task, User  # noqa: E402

app = FastAPI(title="AI Personal Assistant Agent")
_origins = ["http://localhost:5173"]
_origins += [o.strip() for o in os.getenv("FRONTEND_ORIGINS", "").split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_origin_regex=r"https://.*\.onrender\.com",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def access_token_guard(request: Request, call_next):
    """When APP_ACCESS_TOKEN is set (public deployment), require it on the API.

    Locally it is unset, so development stays frictionless. The frontend
    asks for the token once and stores it in localStorage.
    """
    token = os.getenv("APP_ACCESS_TOKEN")
    if token and request.url.path != "/health" and request.method != "OPTIONS":
        if request.headers.get("x-access-token") != token:
            return JSONResponse(status_code=401, content={"detail": "access token required"})
    return await call_next(request)

DEMO_USER_ID = 1


def migrate() -> None:
    """Tiny migration so existing databases gain new task columns."""
    columns = {c["name"] for c in inspect(engine).get_columns("tasks")}
    with engine.begin() as conn:
        if "due_date" not in columns:
            conn.execute(text("ALTER TABLE tasks ADD COLUMN due_date DATE"))
        if "priority" not in columns:
            conn.execute(text(
                "ALTER TABLE tasks ADD COLUMN priority VARCHAR(10) DEFAULT 'normal'"))


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)
    migrate()
    db = SessionLocal()
    try:
        if not db.get(User, DEMO_USER_ID):
            db.add(User(id=DEMO_USER_ID, name="Leen", email="leen@example.com"))
            db.commit()
    finally:
        db.close()


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    due_date: date | None = None
    priority: str = "normal"


def task_out(task: Task) -> dict:
    return {"id": task.id, "title": task.title, "done": task.done,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "priority": task.priority or "normal",
            "created_at": task.created_at.isoformat()}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/chat")
def chat(body: ChatIn, db: Session = Depends(get_db)) -> dict:
    intent, reply = run_agent(DEMO_USER_ID, body.message)
    db.add_all([
        Message(user_id=DEMO_USER_ID, role="user", content=body.message),
        Message(user_id=DEMO_USER_ID, role="assistant", content=reply),
    ])
    db.commit()
    return {"intent": intent, "reply": reply}


@app.get("/tasks")
def list_tasks(db: Session = Depends(get_db)) -> list[dict]:
    tasks = (db.query(Task).filter_by(user_id=DEMO_USER_ID)
             .order_by(Task.done, Task.created_at.desc()).all())
    return [task_out(t) for t in tasks]


@app.post("/tasks", status_code=201)
def create_task(body: TaskIn, db: Session = Depends(get_db)) -> dict:
    task = Task(user_id=DEMO_USER_ID, title=body.title,
                due_date=body.due_date, priority=body.priority)
    db.add(task)
    db.commit()
    db.refresh(task)
    return task_out(task)


@app.patch("/tasks/{task_id}/toggle")
def toggle_task(task_id: int, db: Session = Depends(get_db)) -> dict:
    task = db.get(Task, task_id)
    if task is None or task.user_id != DEMO_USER_ID:
        raise HTTPException(status_code=404, detail="task not found")
    task.done = not task.done
    db.commit()
    return task_out(task)


@app.get("/memories")
def list_memories(db: Session = Depends(get_db)) -> list[dict]:
    items = (db.query(MemoryItem).filter_by(user_id=DEMO_USER_ID)
             .order_by(MemoryItem.created_at.desc()).all())
    return [{"id": m.id, "content": m.content,
             "created_at": m.created_at.isoformat()} for m in items]


@app.get("/stats")
def stats(db: Session = Depends(get_db)) -> dict:
    tasks = db.query(Task).filter_by(user_id=DEMO_USER_ID).all()
    today = date.today()
    return {
        "open_tasks": sum(1 for t in tasks if not t.done),
        "done_tasks": sum(1 for t in tasks if t.done),
        "due_today": sum(1 for t in tasks if not t.done and t.due_date == today),
        "overdue": sum(1 for t in tasks if not t.done and t.due_date and t.due_date < today),
        "memories": db.query(MemoryItem).filter_by(user_id=DEMO_USER_ID).count(),
        "messages": db.query(Message).filter_by(user_id=DEMO_USER_ID).count(),
    }
