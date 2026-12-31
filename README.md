# AI Personal Assistant Agent

مساعد شخصي ذكي: تتكلمين معه بلغة طبيعية، فينشئ مهامك، ويتذكر ما تطلبين حفظه،
ويعرض كل شيء في Dashboard.

## التقنيات ودور كل واحدة

| التقنية | الدور |
|---|---|
| React.js + Vite | واجهة المستخدم والـDashboard |
| Python + FastAPI | الـBackend وواجهات API |
| LangGraph | إدارة خطوات الـAgent: فهم النية ← تنفيذ الأداة ← الرد |
| OpenAI API | فهم اللغة الطبيعية وتوليد الردود الحرة |
| PostgreSQL | تخزين المستخدمين والمهام والذاكرة والرسائل |

## المعمارية

```text
المتصفح (React :5173)
    │  HTTP / JSON
    ▼
FastAPI (:8000) ──► LangGraph Agent
    │                  ├─ فهم النية (Intent)
    │                  ├─ تنفيذ أداة: مهمة / ذاكرة / استرجاع
    │                  └─ محادثة حرة ──► OpenAI API
    ▼
PostgreSQL (users, tasks, memories, messages)
```

قرار تصميمي مهم: أوامر المهام والذاكرة تُنفّذ بقواعد حتمية داخل الـAgent،
حتى لا يدّعي النموذج أنه حفظ شيئًا لم يحفظه فعلًا. النموذج يُستخدم للمحادثة
الحرة مع تمرير ذكرياتك كسياق. وبدون مفتاح OpenAI يشتغل المشروع كاملًا في
وضع تجريبي، فتقدرين تطوّرين بدون تكلفة.

## التشغيل الكامل بـDocker (PostgreSQL)

```powershell
cd ai-personal-assistant
Copy-Item .env.example .env   # ثم ضعي مفتاح OpenAI داخل .env إن أردتِ
docker compose up --build
```

ثم افتحي http://localhost:5173 — الـAPI على http://localhost:8000/docs

## التشغيل السريع بدون Docker (SQLite محليًا)

نافذة أولى — الـBackend:

```powershell
cd ai-personal-assistant\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

نافذة ثانية — الـFrontend:

```powershell
cd ai-personal-assistant\frontend
npm install
npm run dev
```

ثم افتحي http://localhost:5173

## جرّبي هذه الأوامر في المحادثة

- `ذكرني بمراجعة كود الأسبوع الأول`
- `ذكرني بتسليم التقرير بكرة، عاجل` — يفهم تاريخ الاستحقاق والأولوية من كلامك
- `مهامي`
- `ملخص يومي` — المتأخر والمستحق اليوم وعالي الأولوية في رد واحد
- `أنجزت مراجعة كود الأسبوع الأول`
- `تذكر أني أتعلم Go والحوسبة السحابية`
- `وش تتذكر؟`
- أي سؤال حر — يُجاب عبر OpenAI إن وُجد المفتاح، مع استخدام ذكرياتك

## الأمان

- مفتاح OpenAI يعيش في الـBackend فقط (`.env`)، ولا يصل للمتصفح أبدًا
- `.env` داخل `.gitignore` — لا ترفعيه إلى GitHub
- كلمة مرور PostgreSQL في Compose للتطوير المحلي فقط، غيّريها قبل أي نشر

## خارطة التطوير

1. **الآن (MVP):** محادثة + مهام + ذاكرة + Dashboard + مستخدم تجريبي واحد
2. **تسجيل دخول:** JWT وربط كل مستخدم بمهامه وذكرياته
3. **أدوات أكثر:** تقويم، بريد، بحث ويب، تذكيرات مجدولة
4. **ذاكرة ذكية:** Embeddings واسترجاع دلالي بدل آخر 10 ذكريات
5. **Tool Calling:** النموذج يختار الأدوات بنفسه داخل LangGraph مع تأكيد قبل الأفعال الحساسة
6. **النشر:** Frontend على Vercel، وBackend + PostgreSQL على خدمة سحابية مع تنبيه ميزانية
