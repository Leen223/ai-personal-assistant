"""LangGraph agent: understand -> act (tool) -> respond.

Task/memory actions are routed deterministically so the agent never
hallucinates that it saved something. Free-form chat goes to OpenAI
when OPENAI_API_KEY is set, with the user's memories as context.
Without a key, the project still runs fully in rule-based mode.
"""

import os
import re
from datetime import date, timedelta
from typing import TypedDict

from langgraph.graph import END, StateGraph

from .database import SessionLocal
from .models import MemoryItem, Task

CREATE_PREFIXES = ["ذكرني بـ", "ذكرني ب", "ذكرني", "أضف مهمة", "اضف مهمة",
                   "سجل مهمة", "add task", "remind me to", "remind me"]
MEMORY_PREFIXES = ["تذكر أني", "تذكر اني", "تذكر أن", "تذكر ان", "احفظ أني",
                   "احفظ أن", "احفظ", "remember that", "remember"]
COMPLETE_PREFIXES = ["أنجزت", "انجزت", "خلصت", "أكملت", "اكملت", "complete", "done with"]
LIST_PHRASES = ["مهامي", "قائمة المهام", "وش عندي", "list tasks", "my tasks"]
RECALL_PHRASES = ["وش تتذكر", "ماذا تتذكر", "وش تعرف عني", "what do you remember"]
SUMMARY_PHRASES = ["ملخص يومي", "ملخص اليوم", "وش عندي اليوم", "daily summary"]

# Arabic/English relative dates the agent understands in task commands.
DUE_WORDS = [("بعد بكرة", 2), ("بعد غد", 2), ("بكرة", 1), ("غدًا", 1), ("غدا", 1),
             ("اليوم", 0), ("day after tomorrow", 2), ("tomorrow", 1), ("today", 0)]
PRIORITY_WORDS = [("عاجل", "high"), ("مهم جدًا", "high"), ("مهم جدا", "high"),
                  ("أولوية عالية", "high"), ("urgent", "high"), ("high priority", "high"),
                  ("مو مستعجل", "low"), ("أولوية منخفضة", "low"), ("low priority", "low")]


def parse_task_details(text: str) -> tuple[str, date | None, str]:
    """Extract due date and priority words from a task title."""
    title, due, priority = text, None, "normal"
    for word, days in DUE_WORDS:
        if word in title.lower():
            due = date.today() + timedelta(days=days)
            title = re.sub(re.escape(word), "", title, flags=re.IGNORECASE)
            break
    for word, level in PRIORITY_WORDS:
        if word in title.lower():
            priority = level
            title = re.sub(re.escape(word), "", title, flags=re.IGNORECASE)
            break
    title = re.sub(r"\s+", " ", title).strip(" :،.-")
    return title or text, due, priority


def describe_task(task: Task) -> str:
    bits = [task.title]
    if task.priority == "high":
        bits.append("(أولوية عالية)")
    elif task.priority == "low":
        bits.append("(أولوية منخفضة)")
    if task.due_date:
        if task.due_date < date.today():
            bits.append(f"— متأخرة، كانت مستحقة {task.due_date.isoformat()}")
        elif task.due_date == date.today():
            bits.append("— مستحقة اليوم")
        elif task.due_date == date.today() + timedelta(days=1):
            bits.append("— مستحقة بكرة")
        else:
            bits.append(f"— مستحقة {task.due_date.isoformat()}")
    return " ".join(bits)


class AgentState(TypedDict):
    user_id: int
    message: str
    intent: str
    reply: str


def _strip_prefix(text: str, prefixes: list[str]) -> str:
    lowered = text.lower()
    for prefix in prefixes:
        if lowered.startswith(prefix.lower()):
            return text[len(prefix):].strip(" :،.-")
    return text.strip()


def classify(message: str) -> str:
    text = message.strip().lower()
    if any(p in text for p in SUMMARY_PHRASES):
        return "daily_summary"
    if any(text.startswith(p.lower()) for p in CREATE_PREFIXES):
        return "create_task"
    if any(p in text for p in LIST_PHRASES):
        return "list_tasks"
    if any(text.startswith(p.lower()) for p in COMPLETE_PREFIXES):
        return "complete_task"
    if any(p in text for p in RECALL_PHRASES):
        return "recall"
    if any(text.startswith(p.lower()) for p in MEMORY_PREFIXES):
        return "save_memory"
    return "chat"


def understand(state: AgentState) -> AgentState:
    return {**state, "intent": classify(state["message"])}


def act(state: AgentState) -> AgentState:
    intent, message, user_id = state["intent"], state["message"], state["user_id"]
    db = SessionLocal()
    try:
        if intent == "create_task":
            raw = _strip_prefix(message, CREATE_PREFIXES) or "مهمة بدون عنوان"
            title, due, priority = parse_task_details(raw)
            task = Task(user_id=user_id, title=title, due_date=due, priority=priority)
            db.add(task)
            db.commit()
            reply = f"تم، أضفت المهمة: «{describe_task(task)}». تلقاها في لوحة المهام."

        elif intent == "daily_summary":
            today = date.today()
            open_tasks = (db.query(Task).filter_by(user_id=user_id, done=False)
                          .order_by(Task.due_date, Task.created_at).all())
            overdue = [t for t in open_tasks if t.due_date and t.due_date < today]
            due_today = [t for t in open_tasks if t.due_date == today]
            high = [t for t in open_tasks if t.priority == "high" and t not in overdue + due_today]
            done_count = db.query(Task).filter_by(user_id=user_id, done=True).count()
            parts = [f"ملخص يومك: {len(open_tasks)} مهمة مفتوحة، وأنجزت {done_count} حتى الآن."]
            if overdue:
                parts.append("متأخرة:\n" + "\n".join(f"• {describe_task(t)}" for t in overdue))
            if due_today:
                parts.append("مستحقة اليوم:\n" + "\n".join(f"• {describe_task(t)}" for t in due_today))
            if high:
                parts.append("أولوية عالية:\n" + "\n".join(f"• {describe_task(t)}" for t in high))
            if not (overdue or due_today or high):
                parts.append("ما فيه شيء مستعجل اليوم. بداية هادية!")
            reply = "\n".join(parts)

        elif intent == "list_tasks":
            tasks = (db.query(Task).filter_by(user_id=user_id, done=False)
                     .order_by(Task.due_date, Task.created_at).all())
            if not tasks:
                reply = "ما عندك مهام مفتوحة حاليًا. يومك نظيف!"
            else:
                lines = "\n".join(f"• {describe_task(t)}" for t in tasks)
                reply = f"عندك {len(tasks)} مهمة مفتوحة:\n{lines}"

        elif intent == "complete_task":
            hint = _strip_prefix(message, COMPLETE_PREFIXES)
            open_tasks = (db.query(Task).filter_by(user_id=user_id, done=False)
                          .order_by(Task.created_at).all())
            match = next((t for t in open_tasks if hint and hint in t.title), None)
            match = match or (open_tasks[0] if open_tasks else None)
            if match is None:
                reply = "ما لقيت مهمة مفتوحة أكمّلها لك."
            else:
                match.done = True
                db.commit()
                reply = f"أحسنت، علّمت «{match.title}» كمكتملة."

        elif intent == "save_memory":
            content = _strip_prefix(message, MEMORY_PREFIXES)
            if content:
                db.add(MemoryItem(user_id=user_id, content=content))
                db.commit()
            reply = f"حفظتها في ذاكرتي: «{content}»."

        elif intent == "recall":
            memories = (db.query(MemoryItem).filter_by(user_id=user_id)
                        .order_by(MemoryItem.created_at.desc()).limit(10).all())
            if not memories:
                reply = "لسه ما حفظت عنك شيء. قل لي «تذكر أن...» وأحفظها."
            else:
                lines = "\n".join(f"• {m.content}" for m in memories)
                reply = f"هذا اللي أتذكره عنك:\n{lines}"

        else:  # free-form chat
            reply = _llm_reply(db, user_id, message)

        return {**state, "reply": reply}
    finally:
        db.close()


def _llm_reply(db, user_id: int, message: str) -> str:
    if not os.getenv("OPENAI_API_KEY"):
        return ("أنا في الوضع التجريبي بدون مفتاح OpenAI، لكن أقدر أنفّذ أوامر حقيقية. "
                "جرّب: «ذكرني بمراجعة الكود»، «مهامي»، «تذكر أني أحب القهوة»، «وش تتذكر؟»")
    from langchain_openai import ChatOpenAI

    memories = (db.query(MemoryItem).filter_by(user_id=user_id)
                .order_by(MemoryItem.created_at.desc()).limit(10).all())
    memory_text = "\n".join(f"- {m.content}" for m in memories) or "(لا شيء بعد)"
    llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"), temperature=0.4)
    result = llm.invoke([
        ("system", "أنت مساعد شخصي ودود ومختصر. رد بلغة المستخدم. "
                   f"ما تتذكره عن المستخدم:\n{memory_text}"),
        ("human", message),
    ])
    return str(result.content)


def build_graph():
    graph = StateGraph(AgentState)
    graph.add_node("understand", understand)
    graph.add_node("act", act)
    graph.set_entry_point("understand")
    graph.add_edge("understand", "act")
    graph.add_edge("act", END)
    return graph.compile()


agent = build_graph()


def run_agent(user_id: int, message: str) -> tuple[str, str]:
    result = agent.invoke({"user_id": user_id, "message": message,
                           "intent": "", "reply": ""})
    return result["intent"], result["reply"]
