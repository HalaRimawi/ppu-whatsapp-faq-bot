# Assignment 16 — PPU WhatsApp FAQ Bot

مشروع تعليمي غير رسمي عن جامعة بوليتكنك فلسطين، مثل فيديو الواجب.
المسار الأساسي: **WhatsApp → Meta WhatsApp Cloud API → FastAPI on Render → SQLite + Whoosh → Meta messages API → WhatsApp**.
المسار الاختياري المطابق لكتاب Chapter 16: **Twilio Sandbox → /whatsapp-webhook → TwiML**.

## 1. تشغيل محلي على Windows (اختياري قبل النشر)

1. فك ضغط ZIP، وافتح مجلد WhatsApp-FAQ-Bot.
2. تأكد من Python 3.12: في PowerShell اكتب `py -3.12 --version`. إذا لم يكن موجوداً نزّله من https://www.python.org/downloads/ مع Python Launcher.
3. شغّل `setup.bat` مرة واحدة. ثم `test.bat` لفحص المشروع (اختبارات محلية لا ترسل رسائل حقيقية).
4. شغّل `start.bat` واترك النافذة مفتوحة.
5. افتح http://127.0.0.1:8000/health — يجب أن يظهر faq_count: 14 و search: Whoosh.
6. افتح http://127.0.0.1:8000/faqs — هذه البيانات مقروءة من SQLite بالفعل.
7. افتح http://127.0.0.1:8000/docs → POST /ask → Try it out. ضع:
   ```json
   {"question":"هل يوجد ماجستير؟"}
   ```
   واضغط Execute. يجب أن يرجع جواب الدراسات العليا. هذا اختبار محلي وليس WhatsApp.
8. يمكن تشغيل `show_faqs.bat` لعرض صفوف قاعدة البيانات، أو فتح `data/faq.db` ببرنامج DB Browser for SQLite (اختياري).
9. لإيقاف السيرفر اضغط Ctrl+C. لا يلزم إبقاؤه مفتوحاً بعد النشر على Render.

## 2. رفع الكود على GitHub

1. افتح https://github.com/new وسجل الدخول.
2. Repository name: `ppu-whatsapp-faq-bot` (أو اسم فريد)، Public، Create repository.
3. اضغط uploading an existing file / Add file → Upload files.
4. اسحب **محتويات** مجلد WhatsApp-FAQ-Bot، وليس ZIP أو المجلد الخارجي: app.py, faq.py, faqs.json, requirements.txt, .python-version, .gitignore, README.md, render.yaml, .env.example, ملفات bat، tests، PRESENTATION_AR.md. تأكد من أن app.py وrequirements.txt في جذر المستودع. لا ترفع مجلد .venv أو __pycache__ أو data أو أي ملف يحتوي على أسرار.
5. Commit changes.

بديل Git من PowerShell داخل المجلد (مستودع GitHub جديد وفارغ):
```powershell
git init
git add .
git commit -m "Assignment 16 WhatsApp FAQ bot"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/ppu-whatsapp-faq-bot.git
git push -u origin main
```
استبدل الرابط برابط مستودعك الحقيقي.

## 3. نشر FastAPI على Render مثل الفيديو

1. افتح https://dashboard.render.com/ وسجل الدخول بحسابك.
2. New → Web Service → GitHub → Connect ثم اختر المستودع الجديد.
3. اختر الاسم الذي تريده، Branch main، Runtime Python 3، Free instance. اترك Root Directory فارغاً ما دامت الملفات في الجذر.
4. Build Command:
   ```
   pip install -r requirements.txt
   ```
   Start Command:
   ```
   uvicorn app:app --host 0.0.0.0 --port $PORT --no-access-log
   ```
5. اختر Deploy Web Service. انتظر Live. انسخ رابطك الحقيقي مثلاً `https://YOUR-SERVICE.onrender.com`.
6. افتح الرابط مع /health. تظهر meta_configured: false إلى أن تضع إعدادات Meta، وهذا طبيعي.
7. إذا طلب Render إصدار Python، استخدم 3.12 (ملف .python-version موجود). لا تحتاج PostgreSQL أو خدمة قاعدة منفصلة لهذا الواجب.
8. الخدمة المجانية قد تدخل في السكون بعد عدم الاستخدام. افتح /health قبل الاختبار والتسجيل وانتظر استيقاظ الخدمة.
9. SQLite يُنشأ عند تشغيل السيرفر من faqs.json، ثم يقرأ Whoosh صفوف الجدول ويبني الفهرس في الذاكرة. تخزين Render المجاني غير دائم عبر إعادة النشر، لكن الـFAQ ثابت ويُعاد إنشاؤه تلقائياً من الملف المصدر.

## 4. الحصول على رقم WhatsApp تجريبي من Meta (نفس فيديو الدكتور)

1. افتح https://developers.facebook.com/apps/ وسجل الدخول بحسابك على Facebook. إذا طلب التسجيل كمطور أو تأكيد الهوية، أكمل ذلك بنفسك.
2. اضغط Create App. App name مثل `PPU WhatsApp FAQ Bot`، وأدخل بريدك. اختر use case الخاص بـ WhatsApp، مثل Connect with customers through WhatsApp.
3. اربط Business Portfolio موجوداً أو أنشئ واحداً كما في الفيديو باستخدام اسم مشروع تعليمي وبياناتك الصحيحة. قد تختلف تسمية الأزرار بين الحسابات.
4. في التطبيق اختر WhatsApp use case → Customize → Basic setup → Step 1. Try it out، أو WhatsApp → API Setup / Getting Started.
5. اختر Claim a WhatsApp test number. سيظهر رقم تجريبي صادر عن Meta. **هذا هو الرقم الذي يجب عرضه للدكتور، لا رقم شخصي ولا رقم مأخوذ من الفيديو.**
6. انسخ Phone Number ID (ليس رقم الهاتف الظاهر، وليس Messaging account ID) وولّد Access Token. انقل القيم لحسابك في Render فقط.
7. في Send a message from your test number، اختر Recipient → Add recipient phone number. أدخل رقم واتساب الشخصي الصحيح مع رمز الدولة وأكمل كود التحقق إذا طُلب. اختر الرقم من القائمة.
8. أرسل رسالة الاختبار المتاحة (مثل Hello World أو Order Confirmation) من Meta Dashboard. تأكد أنها وصلت فعلياً إلى واتساب الهاتف. هذه تثبت الرقم، لكن لا تثبت عمل البوت بعد.
9. من App Settings → Basic انسخ App Secret (قد تحتاج Show وتأكيد كلمة المرور). لا تصور السر أو الـAccess Token.

## 5. Environment Variables في Render

من صفحة الخدمة → Environment → Add Environment Variable، أضف القيم التالية من تطبيق Meta الخاص بك:

| Key | Value |
|---|---|
| META_PHONE_ID | Phone Number ID من Meta |
| META_TOKEN | Access Token من Meta |
| META_VERIFY_TOKEN | نص سري تختاره بنفسك، مثال للتوضيح فقط: ppu16-verify-YOUR-OWN-RANDOM-TEXT |
| META_APP_SECRET | App Secret من App Settings → Basic |
| META_GRAPH_VERSION | v25.0 (أو الإصدار الظاهر في مثال API الخاص بك) |

- لا تستخدم قيمة المثال كما هي للـVerify Token. أنشئ قيمة خاصة بك، وأعد استخدامها حرفياً في خطوة Webhook.
- App Secret وAccess Token ليسا الشيء نفسه؛ الأول يتحقق من توقيع الرسالة، والثاني يسمح بإرسال الرد.
- اضغط Save, rebuild and deploy أو Save changes حسب الواجهة. انتظر Live.
- افتح `https://YOUR-SERVICE.onrender.com/health` وتأكد من meta_configured: true. هذا يعني وجود القيم، وليس دليلاً على صلاحية التوكن أو وصول الرسائل.
- التوكن المؤقت قد ينتهي بعد نحو 24 ساعة؛ عند انتهاء صلاحيته ولّد توكناً جديداً من Meta، حدّث META_TOKEN في Render وانتظر إعادة النشر. اختبر مرة ثانية قبل التسجيل/العرض.

## 6. Webhook — الربط الفعلي

1. في Meta Dashboard لنفس التطبيق، انتقل إلى إعدادات Webhooks / WhatsApp Configuration. قد تكون ضمن WhatsApp use case → Customize أو Webhooks configuration. إذا ظهرت صفحة Webhooks عامة اختر WhatsApp Business Account وليس User/Page.
2. Callback URL:
   ```
   https://YOUR-SERVICE.onrender.com/webhook
   ```
   استبدل YOUR-SERVICE برابط Render الحقيقي. لا تضع localhost أو /docs أو /whatsapp-webhook (الأخير لـTwilio فقط).
3. Verify Token: نفس القيمة الخاصة التي وضعتها في META_VERIFY_TOKEN.
4. Verify and save. عند النجاح يكون Meta قد أرسل hub.challenge إلى السيرفر وأعاد السيرفر نفس الـchallenge.
5. في Webhook fields اشترك في الحقل **messages** (Subscribe). تحقق أنه Subscribed. إذا لم تجد الحقل، تأكد أنك اخترت WhatsApp Business Account.
6. تأكد من ربط التطبيق بحساب WhatsApp Business Account التجريبي نفسه الذي يحمل Test Number. في واجهة Meta التجريبية يتم ذلك عادة أثناء إعداد WhatsApp. إذا وصلت رسالة الاختبار لكن لم يحصل أي POST على Render، افحص إعدادات Webhook والاشتراك في messages وربط التطبيق بالـWABA قبل تغيير الكود.
7. الآن افتح WhatsApp على هاتفك أو https://web.whatsapp.com/ لنفس الحساب، وافتح محادثة **Test Number الصادر عن Meta**. أرسل سؤالاً من الأسئلة أدناه. يجب أن يأتي رد البوت مباشرة إلى نفس المحادثة.
8. افتح Render Logs: عند استقبال سؤال نصي تظهر رسالة `Meta inbound message received; FAQ lookup completed`، وعند قبول API الرد تظهر `Meta accepted outgoing WhatsApp reply`. الرد الذي يظهر فعلياً على واتساب هو إثبات التسليم.

### أسئلة الاختبار

| السؤال | المتوقع |
|---|---|
| مرحبا | رسالة ترحيب |
| هل يوجد ماجستير؟ | برامج الماجستير والدراسات العليا |
| كم رسوم الساعة؟ | مراجعة الدائرة المالية للرسوم الحالية |
| هل يوجد دبلوم؟ | كلية المهن التطبيقية |
| هل يمكن التحويل من جامعة أخرى؟ | القبول والتسجيل ومعادلة المساقات |
| هل يوجد منح؟ | عمادة شؤون الطلبة |
| أين تقع الجامعة؟ | الخليل |
| كيف أسجل المواد؟ | بوابة الطالب |
| شو الطقس اليوم؟ | fallback: لم يجد جواباً مناسباً |

## 7. أهم الشاشات للتسجيل (3 دقائق)

GitHub repository → Render Live و /health (14 FAQs) → Meta test number مع إخفاء Access Token/App Secret → Meta webhook verified وحقل messages subscribed → WhatsApp Web، إرسال 3 أسئلة أمام الدكتور ومشاهدة الردود → Render Logs إن توفر الوقت.

اقرأ PRESENTATION_AR.md للنص الجاهز. لا تعرض أسرار الحساب، رقمك الشخصي أو كود التحقق.

## 8. إذا لم يصل الرد

| المشكلة | الحل |
|---|---|
| Render build failed | افحص requirements.txt في الجذر وأمرَي Build وStart وإصدار Python |
| /health لا يعمل | انتظر Live؛ قد يكون التطبيق في حالة سكون في Free tier |
| meta_configured false | تحقق من أسماء جميع Environment Variables واحفظ وأعد النشر |
| Verify and save fails | افتح /health أولاً؛ تحقق من رابط /webhook والـVerify Token بحروفه نفسها |
| لم تصل حتى رسالة Meta التجريبية | تحقق من Recipient الصحيح وتحقق الرقم؛ أرسل رسالة من هاتفك إلى Test Number ثم جرب مجدداً |
| رسالة Meta وصلت لكن البوت لا يرد | تحقق من Callback URL وحقل messages والـWABA وحساب Meta الصحيح؛ شغّل سؤالاً جديداً وافتح Render Logs |
| POST rejected / 403 | تحقق App Secret من نفس التطبيق، وليس Access Token |
| Meta API error code 190 / HTTP 401 | توكن قديم أو غير صالح. ولّد Access Token جديداً وحدّث META_TOKEN |
| Meta API error code 131030 | تأكد أن رقمك ضمن قائمة الأرقام المسموح بها للتجربة |
| Meta API error آخر | افحص Phone Number ID وصلاحيات WhatsApp Messaging وToken وGraph API version |
| Custom reply وصل في اختبار /docs فقط | هذا ليس WhatsApp؛ أكمل خطوات Meta وأرسل سؤالاً حقيقياً |

## 9. طريقة Twilio الاختيارية (لتغطية صيغة الكتاب أيضاً)

لا تحتاج إعداد Twilio إذا كنت ستعرض Meta مثل فيديو الدكتور. لكن الكود يحتوي مسار Chapter 16 الفعلي: POST /whatsapp-webhook يقرأ Body وFrom كـForm ويعيد XML باستخدام MessagingResponse.

إذا طلب الدكتور تحديداً Twilio أيضاً:
1. افتح https://console.twilio.com/ → Messaging → Try WhatsApp / WhatsApp Sandbox.
2. من هاتفك أرسل join code الظاهر إلى رقم Sandbox المشترك المعطى لحسابك.
3. خذ Auth Token من حسابك وضعه في Render باسم TWILIO_AUTH_TOKEN. لا تضعه في GitHub.
4. أضف TWILIO_WEBHOOK_URL بقيمة رابط Render الكامل مع /whatsapp-webhook.
5. في Sandbox settings → When a message comes in، ضع نفس الرابط واختر POST ثم Save. تأكد أن Render Live.
6. أرسل سؤالاً إلى رقم Sandbox على WhatsApp، وتحقق من جواب البوت. الكود يتحقق من توقيع Twilio على الطلبات الخارجية.
7. لا تستخدم رقم Meta في Twilio أو العكس.

## ملفات المشروع

- app.py: FastAPI، التحقق من Meta Webhook، استقبال JSON وإرسال الرد عبر Graph API، وTwilio endpoint.
- faq.py: SQLite وWhoosh (RamStorage, QueryParser, OrGroup, BM25F, threshold).
- faqs.json: 14 FAQ أساسية. الإجابات تعليمية، وتحيل إلى موقع PPU للرسوم والمواعيد بدل أرقام قديمة.
- data/faq.db: قاعدة البيانات المحلية؛ تُنشأ تلقائياً إن لم تكن موجودة.
- tests/test_app.py: اختبارات قاعدة البيانات، الأسئلة، fallback، Meta verification، توقيع Meta، الطلب الخارجي المحاكى، وTwiML.
- setup.bat/start.bat/test.bat/show_faqs.bat: تشغيل وفحص Windows.
- render.yaml: بديل اختياري للإنشاء اليدوي عبر Render Blueprint.
- .env.example: قائمة أسماء القيم، وليس ملفاً مستخدماً تلقائياً؛ أدخل الإعدادات في Render.

## المراجع

- فيديو Ass16_whatsapp.mp4 وChapter 16 من NLP textbook.
- https://developers.facebook.com/docs/whatsapp/cloud-api/
- https://developers.facebook.com/docs/graph-api/webhooks/getting-started/
- https://render.com/docs/deploy-fastapi
- https://www.twilio.com/docs/whatsapp/quickstart
- https://www.ppu.edu

الاختبارات المحلية تشمل طلبات محاكاة موقعة وإرسالاً محاكًى إلى Meta. لا يمكن إثبات وصول رسالة واتساب حقيقية إلا بعد إنشاء رقم Meta، النشر، والاختبار من حساب صاحب المشروع.
