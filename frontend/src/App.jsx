import { useCallback, useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function api(path, options, retry = true) {
  const token = localStorage.getItem("assistant_token");
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { "X-Access-Token": token } : {}),
      ...(options?.headers || {}),
    },
  });
  if (res.status === 401 && retry) {
    const entered = window.prompt("أدخلي رمز الوصول الخاص بالمساعد:");
    if (entered) {
      localStorage.setItem("assistant_token", entered.trim());
      return api(path, options, false);
    }
  }
  if (!res.ok) throw new Error(`API ${res.status}`);
  return res.json();
}

export default function App() {
  const [messages, setMessages] = useState([
    { role: "assistant", content: "مرحبًا Leen، أنا مساعدك الشخصي. جرّبي: «ذكرني بمراجعة الكود» أو «تذكر أني أتعلم Go»." },
  ]);
  const [input, setInput] = useState("");
  const [tasks, setTasks] = useState([]);
  const [memories, setMemories] = useState([]);
  const [stats, setStats] = useState({ open_tasks: 0, done_tasks: 0, due_today: 0, overdue: 0, memories: 0, messages: 0 });
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    try {
      const [t, m, s] = await Promise.all([api("/tasks"), api("/memories"), api("/stats")]);
      setTasks(t); setMemories(m); setStats(s); setError("");
    } catch {
      setError("ما قدرت أوصل للـBackend. تأكدي إنه شغال على المنفذ 8000.");
    }
  }, []);

  useEffect(() => { refresh(); }, [refresh]);

  async function send(e) {
    e.preventDefault();
    const text = input.trim();
    if (!text) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", content: text }]);
    try {
      const data = await api("/chat", { method: "POST", body: JSON.stringify({ message: text }) });
      setMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
      refresh();
    } catch {
      setMessages((prev) => [...prev, { role: "assistant", content: "صار خطأ في الاتصال بالـBackend." }]);
    }
  }

  async function toggle(task) {
    await api(`/tasks/${task.id}/toggle`, { method: "PATCH" });
    refresh();
  }

  return (
    <main className="layout">
      <header>
        <h1>AI Personal Assistant Agent</h1>
        <p>React + FastAPI + LangGraph + OpenAI + PostgreSQL</p>
      </header>

      <section className="stats">
        <div className="card"><strong>{stats.open_tasks}</strong><span>مهام مفتوحة</span></div>
        <div className="card"><strong>{stats.due_today}</strong><span>مستحقة اليوم</span></div>
        <div className="card"><strong>{stats.overdue}</strong><span>متأخرة</span></div>
        <div className="card"><strong>{stats.done_tasks}</strong><span>مهام مكتملة</span></div>
        <div className="card"><strong>{stats.memories}</strong><span>ذكريات محفوظة</span></div>
        <div className="card"><strong>{stats.messages}</strong><span>رسائل</span></div>
      </section>

      {error && <p className="error">{error}</p>}

      <section className="grid">
        <div className="panel chat">
          <h2>المحادثة مع الـAgent</h2>
          <div className="messages">
            {messages.map((m, i) => (
              <div key={i} className={`bubble ${m.role}`}>{m.content}</div>
            ))}
          </div>
          <form onSubmit={send} className="composer">
            <input value={input} onChange={(e) => setInput(e.target.value)}
              placeholder="اكتبي أمرًا أو سؤالًا..." />
            <button type="submit">إرسال</button>
          </form>
        </div>

        <div className="side">
          <div className="panel">
            <h2>المهام</h2>
            {tasks.length === 0 && <p className="muted">لا مهام بعد. اطلبي من المساعد إضافة مهمة.</p>}
            {tasks.map((t) => {
              const today = new Date().toISOString().slice(0, 10);
              const overdue = !t.done && t.due_date && t.due_date < today;
              return (
                <label key={t.id} className={t.done ? "task done" : "task"}>
                  <input type="checkbox" checked={t.done} onChange={() => toggle(t)} />
                  <span className="task-title">{t.title}</span>
                  {t.priority === "high" && <span className="badge high">أولوية عالية</span>}
                  {t.priority === "low" && <span className="badge low">أولوية منخفضة</span>}
                  {t.due_date && (
                    <span className={overdue ? "badge overdue" : "badge due"}>
                      {overdue ? `متأخرة · ${t.due_date}` : t.due_date === today ? "اليوم" : t.due_date}
                    </span>
                  )}
                </label>
              );
            })}
          </div>
          <div className="panel">
            <h2>الذاكرة</h2>
            {memories.length === 0 && <p className="muted">لا ذكريات بعد. جرّبي: «تذكر أني أتعلم Go».</p>}
            {memories.map((m) => <p key={m.id} className="memory">• {m.content}</p>)}
          </div>
        </div>
      </section>
    </main>
  );
}
