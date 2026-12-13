# تسليم مرحلة PostgreSQL — CyberShield

التاريخ: 13 ديسمبر 2026.

## النتيجة

التطبيق الأساسي اكتمل محليًا: الواجهة المعتمدة ← Flask يصحّح ← PostgreSQL يحفظ
فعليًا ← الواجهة تعرض الدرجة وتوضح أن الحفظ نجح. قاعدة البيانات المستقلة اسمها
`cybershield`، على `127.0.0.1:55432` فقط. مفيش بيانات شخصية محفوظة.

تم اعتماد النسخة المحمولة قبل تنزيلها. PostgreSQL الموجود فعليًا هو 17.12؛
الأرشيف اتراجع مقابل SHA-256 المنشور من EDB قبل فكّه وتشغيله:

```text
a8cc32b7b87f849fe02f53a07a08f5f3fea1941bd607d347f1454e0502806a08
```

مصادر التنزيل والتشغيل:
[صفحة Windows الرسمية](https://www.postgresql.org/download/windows/)،
[أرشيفات EDB](https://www.enterprisedb.com/download-postgresql-binaries)،
[بصمة الأرشيف](https://get.enterprisedb.com/postgresql/postgresql-17.12-4-windows-x64-binaries.zip.sha256)،
[شرح pg_ctl والإيقاف النظيف](https://www.postgresql.org/docs/17/app-pg-ctl.html).

## شكل الجدول — بالمصري

عندنا جدول واحد اسمه `quiz_results`. اعتبره سجل: كل سطر فيه محاولة امتحان مستقلة.

| العمود | النوع | معناه |
| --- | --- | --- |
| `id` | `UUID PRIMARY KEY` | رقم مرجعي فريد للمحاولة؛ ماينفعش يتكرر أو يبقى فاضي |
| `score` | `SMALLINT NOT NULL` | عدد الإجابات الصحيحة؛ رقم صحيح صغير |
| `total` | `SMALLINT NOT NULL` | إجمالي الأسئلة؛ حاليًا التطبيق بيبعت 5 |
| `created_at` | `TIMESTAMPTZ NOT NULL` | وقت المحاولة؛ قاعدة البيانات بتحطه تلقائيًا مع مراعاة المنطقة الزمنية |

الـPrimary Key هو العمود اللي بيميز كل سطر عن التاني. UUID بيتولد في Flask لكل
محاولة؛ حتى لو نفس الدرجة اتكررت، المرجع مختلف. اختبار تكرار نفس المرجع أثبت
أن قاعدة البيانات بترفضه.

القيود بتشترط `total > 0` و`0 <= score <= total`. مفيش أعمدة اسم أو بريد أو رقم
طالب، ولا جداول Users/Admins/Questions. النسبة محسوبة من الدرجة والإجمالي، ومش
محتاجة عمود زيادة. ملف schema.sql لم يتغير إطلاقًا؛ SHA-256:

```text
FEDEEA1E12813A0444D360E167A75056A09A37EDF1F8BB320CFD48220ADE5798
```

## مين بيقدر يعمل إيه؟

- `cybershield_admin`: حساب تجهيز منفصل للنسخة المحلية؛ لا يستخدمه Flask.
- `cybershield_owner`: مالك قاعدة البيانات والجدول، NOLOGIN، فلا يدخل كتطبيق.
- `cybershield_app`: حساب Flask. مسموح CONNECT وUSAGE وSELECT وINSERT فقط.

اتاختبر فعليًا أن حساب التطبيق ليس Superuser، ولا يستطيع إنشاء قواعد بيانات
أو أدوار، أو إنشاء جداول، أو UPDATE/DELETE/TRUNCATE. المنفذ محلي فقط، والمصادقة
SCRAM-SHA-256. لم تُثبّت خدمة Windows ولم يُعدّل PATH.

## Flask بيتصل ويحفظ إزاي؟

`scripts/run_local.py app` يقرأ بيانات الاتصال من ملف محلي خاص مستبعد من Git،
ويمررها إلى Flask في متغير البيئة `DATABASE_URL`، مع `RESULT_STORAGE=postgresql`.
مفيش كلمة سر في الكود أو أوامر التشغيل أو الصور أو التقرير.

عند Finish Exam أو انتهاء الوقت، JavaScript يبعت الإجابات فقط. Flask يتحقق ويصحح
على السيرفر، ويولد UUID، وينفذ:

```python
conn.execute(
    'INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s) RETURNING *',
    (result_id, score, 5),
)
```

`INSERT` بيضيف سطر جديد، و`RETURNING` بيرجع السطر اللي اتضاف ومعاه التاريخ.
الخروج الناجح من `with psycopg.connect(...)` بيعمل COMMIT؛ يعني يثبت المعاملة.
بعد نجاحه فقط يرجع `saved=true` وHTTP 201. لو المعاملة فشلت، الكود لا يدّعي نجاح
الحفظ. لا يوجد تخزين بديل في الذاكرة أو Mock Database لإثبات الحفظ.

الاسترجاع متاح في `GET /api/results/<uuid>` بدون إعادة خانة استرجاع للواجهة:

```python
conn.execute('SELECT * FROM quiz_results WHERE id = %s', (result_id,))
```

`SELECT` بيقرأ السجل اللي مرجعه مطابق. الاسم يفضل في الصفحة فقط ولا يُرسل أو يُخزن.

## الحماية من SQL Injection

الـ`%s` مكان لقيمة، والقيم بتتبعت منفصلة في tuple. مكتبة Psycopg بتتعامل معاها
كبيانات، مش أجزاء من أمر SQL. مابنعملش جمع نصوص أو f-string لبناء الاستعلام من
مدخلات المستخدم. معرف النتيجة يُتحقق منه كـUUID، والإجابات تستخدم معرفات معروفة
واختيارات صحيحة فقط. اختبار معرف سؤال يحوي نص حقن اترد بـ400، ومحاولة مرجع غير
صحيح اتردت بـ404، وعدد السجلات لم يتغير.

## أوامر SQL المستخدمة

الأوامر الفعلية الموثقة، بدون كلمات السر، موجودة في [database_setup.sql](database_setup.sql).
أهمها: CREATE ROLE للحسابات؛ CREATE DATABASE للقاعدة؛ REVOKE لإزالة الصلاحيات
الافتراضية؛ GRANT لتحديد CONNECT/USAGE/SELECT/INSERT؛ ثم تنفيذ schema.sql الأصلي.
كلمات السر اتولدت محليًا واتمررت بأمان أثناء التجهيز، وليست في ملف SQL التوثيقي.

لرؤية النتائج الفعلية:

```sql
SELECT id, score, total, created_at
FROM quiz_results
ORDER BY created_at DESC;

SELECT count(*) AS saved_attempts,
       count(DISTINCT id) AS independent_references
FROM quiz_results;
```

## الاختبارات العملية وأدلة الاستمرارية

| الفحص | النتيجة الفعلية |
| --- | --- |
| الاختبارات كاملة قبل اختبارات الاستمرارية | 50 ناجح؛ لا اختبارات متخطّية |
| الواجهة مع Flask وPostgreSQL | 5/5 و0/5 و3/5 و4/5؛ النسب صحيحة وsaved=true |
| انتهاء الوقت بإجابتين صحيحتين | 2/5 و40%؛ سجل حقيقي محفوظ |
| انتهاء الوقت بدون إجابات | 0/5 و0%؛ سجل حقيقي محفوظ |
| محاولات متعددة | 7 محاولات من المتصفح؛ مراجع مختلفة؛ كل واحدة تطابقت مع SELECT والاسترجاع |
| نقطة الأساس قبل إعادة التشغيل | 12 سجل فعلي: 5 من اختبارات Python و7 من المتصفح |
| إعادة تشغيل Flask | نفس الـ12 سجل بكل القيم والمراجع؛ الـ7 محاولات تُسترجع بنجاح |
| إعادة تشغيل PostgreSQL | إيقاف نظيف بـpg_ctl restart -m fast؛ نفس الـ12 سجل دون تغيير |
| إعادة تشغيل الاختبارات كاملة بعد إعادة التشغيل | 50 ناجح، دون تحذيرات أو اختبارات متخطّية |
| العدد النهائي عند التسليم | 17 سجل، كل واحد له مرجع مستقل؛ إعادة الاختبارات أضافت 5 سجلات صحيحة |
| قيود قاعدة البيانات | رفض الدرجات غير الصالحة وUUID المتكرر، مع rollback لمحاولات الاختبار |
| خطأ الشبكة في المتصفح | رسالة خطأ دون نتيجة وهمية؛ هذا الاختبار فقط يحاكي فشل الشبكة |

كل درجات النجاح السابقة رجعت من التطبيق والقاعدة الحقيقيين، وليس ردودًا تجريبية.
اختبارات التخزين المعزولة القديمة موجودة ضمن الاختبارات، لكنها ليست دليلنا على
الحفظ الحقيقي؛ الدليل هو سجلات PostgreSQL نفسها ومقارنتها عبر إعادة التشغيل.

أوامر الاختبارات المنفذة من مجلد المشروع:

```powershell
.\.venv\Scripts\python.exe scripts/run_local.py tests
$env:PLAYWRIGHT_PATH = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright"
.\.venv\Scripts\python.exe scripts/run_local.py browser
.\.venv\Scripts\python.exe scripts/verify_persistence.py baseline
# تم إيقاف Flask وإعادة تشغيله بنفس حساب التطبيق:
.\.venv\Scripts\python.exe scripts/run_local.py app
.\.venv\Scripts\python.exe scripts/verify_persistence.py after-flask-restart
.\.venv\Scripts\python.exe scripts/local_postgres.py restart
.\.venv\Scripts\python.exe scripts/verify_persistence.py after-postgres-restart
.\.venv\Scripts\python.exe scripts/run_local.py tests
```

## الصور والأدلة

صور SQL هي صور لتقرير نصي يعرض مخرجات psql الفعلية؛ ليست صور pgAdmin ولا بيانات
مصطنعة. كل صورة موضح عليها أنها لقطة نصية ثابتة من القاعدة الحقيقية، دون كلمات سر.

- [الواجهة بنتيجة حقيقية محفوظة 4/5](database-evidence/gui-saved-result.png).
- [SELECT قبل إعادة التشغيل: 12 سجل](database-evidence/before-restarts.png).
- [SELECT بعد إعادة PostgreSQL: نفس 12 سجل](database-evidence/after-postgres-restart.png).
- [SELECT النهائي والصلاحيات: 17 سجل](database-evidence/final-select.png).
- [النص الأصلي الكامل لمخرجات psql](database-evidence/final-select.txt).
- [مقارنة البيانات بعد Flask](database-evidence/after-flask-restart.json).
- [مقارنة البيانات بعد PostgreSQL](database-evidence/after-postgres-restart.json).

## الملفات التي تغيرت أو أضيفت

- `.env.example`: مثال الاتصال بالحساب المحدود والمنفذ المحلي وتفعيل PostgreSQL، بدون أسرار.
- `tests/test_app.py`: اختبار PostgreSQL لم يعد يحاول إنشاء الجدول بحساب التطبيق المحدود.
- `tests/backend-browser.cjs`: يعمل في وضعي عدم التخزين والتخزين الحقيقي؛ يتحقق من saved والاسترجاع واستقلال المراجع.
- `tests/test_postgresql.py`: اختبارات حقيقية للصلاحيات والجدول والقيود والحفظ والحقن.
- `scripts/local_postgres.py`: إدارة النسخة المحمولة وتجهيز الحسابات والقاعدة وتشغيل psql للفحص.
- `scripts/run_local.py`: تشغيل Flask والاختبارات بمتغيرات البيئة دون عرض الأسرار.
- `scripts/verify_persistence.py`: مقارنة السجلات الفعلية قبل وبعد إعادة التشغيل.
- `scripts/inspect_database.sql`: استعلامات SELECT للجدول والسجلات والصلاحيات.
- `scripts/capture_database_evidence.cjs`: تصوير مخرجات SQL الحقيقية في تقرير نصي واضح.
- `README.md` وملفات التقرير والأدلة: تحديث التشغيل والتوثيق.
- `.local/postgresql/`: ملفات التشغيل والبيانات وكلمات السر المحلية، كلها مستبعدة من Git.

ملفات `app.py` و`questions.py` والـHTML والـCSS والـJavaScript و`schema.sql` لم تتغير
في هذه المرحلة. الأسئلة الخمسة والتصحيح وتصميم الواجهة كما اعتمدهم صاحب المشروع.

## التشغيل والملاحظات المتبقية

بعد إعادة تشغيل الجهاز: شغل PostgreSQL ثم Flask. النسخة المحمولة ليست خدمة
تبدأ تلقائيًا مع Windows؛ ده قرار مقصود وفق الموافقة على النسخة المحمولة.

```powershell
.\.venv\Scripts\python.exe scripts/local_postgres.py start
.\.venv\Scripts\python.exe scripts/run_local.py app
```

واجهة المعاينة: http://127.0.0.1:5000/?phase=database-review .
لإيقاف القاعدة بأمان استخدم `local_postgres.py stop`، ولا تحذف مجلد data.
لو القاعدة شغالة بالفعل، استخدم status بدل تشغيل نسخة تانية.

بدأت تهيئة الملفات من الحساب المعزول، لكن تشغيل PostgreSQL احتاج حساب Windows
العادي بسبب قيود restricted-token؛ تم ضبط الوصول المحلي وتشغيله بنجاح. أول
تشغيل للاختبارات أظهر تحذيرًا في cache، فتم تعطيل cache للاختبارات المحلية؛ آخر
تشغيل نظيف بالكامل. لا توجد مشكلة وظيفية متبقية في الحفظ أو الاسترجاع أو الاستمرارية
ضمن الاختبارات المنفذة. الملفات المحلية الخاصة والبيانات ينبغي نسخها احتياطيًا
عند الحاجة؛ النقل والنسخ الاحتياطي التلقائي ليسا جزءًا من هذه المرحلة.

التطبيق الأساسي جاهز للانتقال إلى تنفيذ Docker بعد اعتماد أحمد والـProject Manager.
Docker وKubernetes وVM وHybrid لم يبدأوا، ولم يتم push أو نشر أو تغيير صلاحيات GitHub.
اختبارات التطبيق المحلي لا تعني اكتمال بنود النشر أو استحقاق درجاتها قبل تنفيذها.
