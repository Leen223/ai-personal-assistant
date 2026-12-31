# نشر المشروع على الإنترنت

الخطة: الكود على GitHub (مستودع خاص)، والتشغيل على Render —
الـBackend وقاعدة PostgreSQL والـFrontend كلها من ملف `render.yaml` واحد.

> تنبيه أمان: المشروع فيه مستخدم تجريبي واحد بدون تسجيل دخول، لذلك
> النشر العام محمي برمز وصول `APP_ACCESS_TOKEN` تختارينه أنتِ.
> الواجهة تطلبه مرة واحدة وتحفظه في متصفحك. لا تشاركيه مع أحد.

## 1) ارفعي الكود إلى GitHub

أنشئي مستودعًا **خاصًا** (Private) فارغًا على GitHub باسم
`ai-personal-assistant`، ثم من مجلد المشروع في PowerShell:

```powershell
cd "$HOME\Downloads\ai-personal-assistant\ai-personal-assistant"
git init
git add .
git status   # تأكدي أن .env غير موجود في القائمة
git commit -m "AI Personal Assistant Agent MVP"
git branch -M main
git remote add origin https://github.com/USERNAME/ai-personal-assistant.git
git push -u origin main
```

استبدلي USERNAME باسم حسابك. إذا طلب Git تسجيل الدخول، سجّلي عبر المتصفح.

## 2) انشري على Render

1. أنشئي حسابًا على https://render.com واربطيه بـGitHub
2. من لوحة التحكم: **New → Blueprint** واختاري مستودعك
3. Render يقرأ `render.yaml` ويقترح: قاعدة بيانات + Backend + Frontend
4. أثناء الإنشاء بيطلب قيمًا سرية:
   - `APP_ACCESS_TOKEN`: اختاري رمزًا طويلًا عشوائيًا واحفظيه عندك
   - `OPENAI_API_KEY`: اتركيه فارغًا للوضع التجريبي، أو ضعي مفتاحك
   - `VITE_API_URL`: اتركيه مؤقتًا، بنرجع له في الخطوة التالية
5. اضغطي **Apply** وانتظري انتهاء البناء

## 3) اربطي الواجهة بالـBackend

1. افتحي خدمة `ai-assistant-backend` وانسخي رابطها
   (شكله `https://ai-assistant-backend.onrender.com`)
2. افتحي `https://الرابط/health` للتأكد أنه يرد بـ`{"status":"ok"}`
3. في خدمة `ai-assistant-frontend` ← Environment:
   ضعي `VITE_API_URL` = رابط الـBackend، ثم **Manual Deploy → Deploy latest commit**
4. افتحي رابط الـFrontend، وأدخلي رمز الوصول إذا طلبه، وجرّبي «ملخص يومي»

## ملاحظات مهمة

- الخطط المجانية في Render تنام بعد الخمول، فأول طلب بعد فترة يكون بطيئًا،
  وقاعدة البيانات المجانية لها حدود ومدة — راجعي لوحة Render قبل الاعتماد عليها
- أي تعديل تدفعينه إلى GitHub (`git push`) يعيد النشر تلقائيًا
- بياناتك المحلية لا تنتقل للسحابة؛ قاعدة الإنتاج تبدأ فارغة
- الخطوة التالية قبل مشاركة الرابط مع أي شخص: تسجيل دخول حقيقي لكل مستخدم
