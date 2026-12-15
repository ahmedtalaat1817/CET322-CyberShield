# CyberShield — تقرير تسليم مرحلة VM

التاريخ: 15 ديسمبر 2026. التنفيذ والاختبارات اكتملوا ضمن الحدود الموضحة؛ الاعتماد والـPush لسه مطلوبين.

## النتيجة والمتطلبات

الموقع: http://192.168.18.130/ — تم فتحه وحل الاختبار من Chrome على Windows.
حسب تعليمات صاحب المشروع، المطلوب الرسمي تطبيق داخل Ubuntu VM، تقديمه باستخدام Nginx، قاعدة بيانات، وتشغيل من متصفح Windows مع خطوات قابلة للتكرار.
الملف الرسمي نفسه لم يُفتح في جلسة التنفيذ؛ الإشارة لصفحة 3 منقولة من تسليم صاحب المشروع.
الملف المنقول يذكر VirtualBox والتنفيذ على VMware؛ موافقة المدرس على الاختلاف غير مؤكدة.
استخدام VM واحدة وWaitress وsystemd ومسارات الملفات والنسخ الاحتياطي قرارات تنفيذية لتحقيق المطلوب.

## البيئة الفعلية

- Username: a14؛ hostname: docker-host؛ IP: 192.168.18.130.
- النظام الحالي Ubuntu 26.04.1 LTS؛ kernel 7.0.0-42-generic.
- الفحص الأول كان أظهر Ubuntu 24.04.5؛ النظام اختلف لاحقًا. سبب التغيير لم يُتحقق منه.
- سكريبت التجهيز لا يحتوي ترقية شاملة أو do-release-upgrade.
- Python 3.12.3؛ Git 2.43.0؛ Nginx 1.24.0؛ PostgreSQL 18.7.
- Python وGit وNginx وأدوات venv كانت موجودة. تم إنشاء .venv وتثبيت متطلبات المشروع داخل Ubuntu.
- PostgreSQL server/client تم تثبيتهما داخل Ubuntu بأمر sudo نفذه صاحب المشروع.
- لم يتم تغيير Docker أو Kubernetes أو استخدامهما، ولم تتعدل نسخة التطبيق الأساسية على Windows.

## Architecture Diagram

```mermaid
flowchart LR
    W["Windows browser"] -->|"LAN HTTP :80"| N["Nginx"]
    subgraph VM["Ubuntu VM — VMware"]
        N -->|"127.0.0.1:5000"| F["Waitress + Flask / systemd"]
        F -->|"127.0.0.1:5432"| P[("PostgreSQL / cybershield")]
    end
```

## الملفات المضافة والمتغيرة

- deploy/vm/provision.py: تجهيز PostgreSQL والأدوار والإعدادات والخدمات؛ يرفض استبدال إعداد CyberShield موجود.
- deploy/vm/cybershield.service: تشغيل Waitress عبر systemd بالمستخدم a14.
- deploy/vm/nginx.conf: reverse proxy مع الاحتفاظ بالموقع الافتراضي.
- deploy/vm/check.py: تشغيل مجموعة الاختبارات الحالية ضد PostgreSQL الحقيقي دون طباعة الأسرار.
- deploy/vm/verify_deployment.py: اختبار الاستمرارية والاسترجاع وقياس التشغيل والذاكرة.
- deploy/vm/README.md: تعليمات إعادة التنفيذ والتشغيل.
- docs/vm-evidence/: صور المتصفح ونتائج SQL ولقطات السجلات والقياسات.
- docs/VM_HANDOVER_AR.md وهذا التقرير في فهرس docs/INDEX.md.

الإعدادات المحلية خارج Git: /etc/cybershield/app.env، و/etc/systemd/system/cybershield.service، وملف Nginx ورابطه داخل sites-available وsites-enabled.
بيانات PostgreSQL موجودة في /var/lib/postgresql/18/main.
نسخة إعدادات Nginx السابقة محفوظة في /var/backups/cybershield/20261215T214903Z بصلاحيات مقيدة؛ دي نسخة إعدادات، مش نسخة احتياطية لقاعدة البيانات.

## قاعدة البيانات والأمان

تم إعادة استخدام schema.sql دون تعديل: جدول quiz_results بأعمدة id UUID PRIMARY KEY وscore SMALLINT وtotal SMALLINT وcreated_at TIMESTAMPTZ ونفس قيود صحة الدرجات والإجمالي.
cybershield_owner حساب ملكية NOLOGIN؛ cybershield_app حساب تطبيق بصلاحيات CONNECT وUSAGE وSELECT وINSERT فقط.
اختبار الصلاحيات الحقيقي نجح؛ حساب التطبيق لا يملك UPDATE/DELETE/TRUNCATE/CREATE/TEMP أو صلاحيات المدير.
كلمة المرور مولدة عشوائيًا وموجودة فقط في /etc/cybershield/app.env خارج المستودع، بصلاحية root:a14 و0640 داخل مجلد 0750.
الاسم لا يغادر الواجهة ولا يُخزن في القاعدة. لم تُضمّن كلمات مرور في التقرير أو الصور.
التطبيق يستخدم Parameterized Queries المعتمدة. الفحص أكد أن Flask وPostgreSQL يستمعان على loopback فقط، وNginx على المنفذ 80.
الوصول الحالي HTTP داخل الشبكة المحلية؛ HTTPS والنشر العام لم يتم إعدادهما.

## الأوامر الرئيسية المنفذة

تم تأكيد GitHub SSH برسالة Hi ahmedtalaat1817. أوامر Git استخدمت مفتاح github_ed25519 الموجود داخل Ubuntu والخدمة التي فتحها صاحب المشروع. كلمات مرور المفاتيح وsudo أُدخلت عنده فقط.

```bash
git ls-remote --heads git@github.com:ahmedtalaat1817/CET322-CyberShield.git
git clone --branch vm --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield
cd /home/a14/CET322-CyberShield
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
sudo python3 deploy/vm/provision.py
.venv/bin/python deploy/vm/check.py
sudo .venv/bin/python deploy/vm/verify_deployment.py
systemctl is-active cybershield nginx postgresql@18-main
curl -fsS http://192.168.18.130/health/ready
pg_lsclusters
ss -ltn
python3 -m py_compile deploy/vm/provision.py deploy/vm/check.py deploy/vm/verify_deployment.py
systemd-analyze verify deploy/vm/cybershield.service
git diff --exit-code HEAD -- app.py questions.py schema.sql static templates tests requirements.txt requirements-dev.txt
```

داخل provision.py: apt-get update ثم apt-get install -y --no-install-recommends postgresql postgresql-client؛ إنشاء أدوار وقاعدة المشروع فقط وتطبيق schema.sql؛ nginx -t؛ systemctl daemon-reload؛ systemctl enable --now cybershield.service؛ systemctl reload nginx.
داخل verify_deployment.py: restart cybershield ثم restart postgresql@18-main ثم stop/start cybershield، مع فحوص HTTP وSQL والاسترجاع.
كل أوامر SQL والتجهيز الكاملة موجودة في السكريبتات، دون أسرار ثابتة.

## الاختبارات الفعلية

| الاختبار | النتيجة |
|---|---|
| قبل PostgreSQL | 43 passed, 7 skipped في 0.33 ثانية |
| بعد الربط الحقيقي | 50 passed في 0.55 ثانية؛ بدون تخطي |
| التصحيح والتحقق والقيود والصلاحيات | نجحت ضمن الـ50 اختبار، بما يشمل 5/5 و0/5 و3/5 والإجابات الناقصة |
| Chrome على Windows | البداية والأسئلة الخمسة والسابق/التالي والاحتفاظ بالإجابة واستمرار المؤقت وFinish Exam |
| نتيجة المتصفح | 5/5 و100% وBACKEND RESULT وتأكيد الحفظ |
| SELECT فعلي | 6 سجلات؛ آخر نتيجة 5/5 ومعرّفها d4393a62-e2f7-4ae8-adb6-240d9e493d3e |
| بعد restart التطبيق | نفس الست سجلات بكل القيم |
| بعد restart PostgreSQL | نفس الست سجلات بكل القيم |
| استرجاع المراجع بعد restart | 6 من 6 نجحوا |
| إيقاف التطبيق | Nginx رجع 502، ثم عاد الموقع بعد start |
| سلامة التطبيق | git diff أكد عدم تغيير الواجهة والأسئلة والتصحيح والـSchema والمتطلبات والاختبارات |
| الفحص النهائي | الخدمات الثلاث active وhealth/ready رجع ready |

اختبار انتهاء الدقيقتين كاملًا في المتصفح على VM لم يُعَد؛ اختبار الإجابات الناقصة على السيرفر والقاعدة نجح.
فحص systemd قبل تثبيت PostgreSQL أبلغ عن dependency غير موجودة، ونجح بعد التثبيت.
إعادة سكريبت الاستمرارية اتمنعت عمدًا بسبب وجود verification.json للحفاظ على أول دليل؛ دي مش مشكلة في PostgreSQL.

## القياسات الفعلية

المصدر docs/vm-evidence/verification.json الساعة 23:54:35 بتوقيت القاهرة. قراءة واحدة بعد هدوء 10 ثواني؛ مش متوسط أداء أو قياس إقلاع VM.

| القياس | النتيجة |
|---|---|
| بدء التطبيق حتى HTTP ready | 0.233 ثانية |
| restart التطبيق حتى HTTP ready | 0.251 ثانية |
| restart PostgreSQL حتى HTTP ready | 2.350 ثانية |
| ذاكرة Flask/Waitress حسب systemd | 29.48 MiB |
| ذاكرة Nginx حسب systemd | 5.79 MiB |
| ذاكرة PostgreSQL حسب systemd | 25.33 MiB |
| ذاكرة VM المستخدمة | 1564 MiB من 7889 MiB، تشمل سطح المكتب والنظام |
| checkout بما فيه .venv وGit وقت القياس | 51 MiB تقريبًا |
| بيانات PostgreSQL cluster | 63 MiB تقريبًا |
| قرص النظام | 30 GiB إجمالي، 15 GiB مستخدم، 14 GiB متاح حسب df المقرب |

قياس الأربع نسخ اكتمل يوم 16 ديسمبر؛ التفاصيل والأدلة في الملحق التالي.

## أدلة التنفيذ

داخل docs/vm-evidence توجد start-screen.jpg وexam-screen.jpg وsaved-result-5-of-5.jpg، وكلها صور حقيقية من Chrome على Windows بعنوان VM.
results-select.txt ناتج استعلام SELECT حقيقي؛ before-restarts.json وafter-app-restart.json وafter-postgres-restart.json تثبت تطابق السجلات، وverification.json يحفظ القياسات.
لم يتم إنتاج صورة مصطنعة لشاشة PostgreSQL؛ دليل SQL نص فعلي.

## شرح المناقشة بالمصري

المتصفح بيكلم Nginx، وهو بيمرر الطلب لـWaitress اللي بيشغّل Flask. Flask بيبعت الأسئلة من غير الإجابات الصحيحة، ويصحح على السيرفر ويحفظ الدرجة في PostgreSQL.
قاعدة البيانات مستقلة عن عملية Python، فإغلاق التطبيق ما مسحش النتائج. وإعادة تشغيل PostgreSQL ما مسحتش النتائج لأنها محفوظة على قرص الـVM.
systemd بيشغّل التطبيق مع النظام وبيعيد تشغيله لو فشل. ظهور 502 لما وقفنا التطبيق معناه إن Nginx شغال لكن الخدمة الخلفية واقفة؛ البيانات فضلت موجودة.

## حالة Git والمتبقي

الحساب ahmedtalaat1817؛ المستودع https://github.com/ahmedtalaat1817/CET322-CyberShield ؛ الفرع vm؛ نقطة البداية c3c505818b25a308691bc2eb5138ba578232a123.
الإضافات محلية داخل Ubuntu؛ لم يتم Commit أو Push أو Merge، وmain لم يتغير. نسخة التقرير وأدلة التسليم على Windows خارج مجلد التطبيق الأساسي.
الأدلة تخص PostgreSQL على Ubuntu، وليست إعادة استخدام لأدلة قاعدة Windows.
بند VM في الـrubric حسب التسليم درجتان؛ نجاح التنفيذ لا يثبت الحصول على الدرجة قبل التقييم.
يلزم اعتماد صاحب المشروع والـProject Manager وتأكيد قبول VMware بدل VirtualBox. Push يحتاج موافقة منفصلة بعد عرض قائمة الملفات وحجمها وفحص الأسرار.
لا انتقال إلى Docker أو أي مرحلة أخرى قبل تعليمات جديدة.

## Final review addendum — 2026-12-16

Technical VM approval was relayed by the owner. Current /etc/os-release confirms
Ubuntu 26.04.1 LTS; captured verbatim in vm-evidence/os-release-20261216.txt.
The historical initial 24.04.5 observation is retained and clearly distinguished.
Four additional temporary copies used ports 5101-5104, the existing code/venv/DB
and one invocation after script preparation. This required four process launches
and four port overrides, with zero additional checkouts, environments, DBs or
persistent services. Script preparation time was not measured.
All four became ready in 0.739 seconds. The original service kept its PID,
passed all 27 sampled health checks and retained all six database rows.
All temporary processes stopped and their ports closed after measurement.
Combined RSS: 205112 KiB; includes shared pages and is not unique RAM.
This is four extra processes in one VM, not four VMs or a load-balancing test.
Evidence: vm-evidence/four-copies.json.
No commit, push, merge, Windows modification or other deployment stage was done.
Commit and push to vm require explicit owner approval; main stays unchanged.

## مراجعة ما قبل الرفع — 16 ديسمبر 2026

تم تأكيد الحساب ahmedtalaat1817 والـRemote المعتمد، وفرعا main وvm البعيدان ما زالا على c3c505818b25a308691bc2eb5138ba578232a123.
تم فحص كل ملفات النسخة المرشحة نصيًا، ومراجعة صور الأدلة بصريًا بعد مطابقة بصماتها. لم يظهر تطابق مع كلمة مرور PostgreSQL الحالية أو DATABASE_URL الحقيقي أو أنماط المفاتيح الخاصة والتوكنات المعروفة.
تم التحقق من تجاهل .venv و.local و.env والنسخ الاحتياطية المحلية والـCache، ومن سلامة روابط Markdown وتركيب Python. الفحص لا يدّعي ضمان اكتشاف كل سر ممكن.
تم تأكيد عدم تغيير ملفات التطبيق المعتمدة. لم يُنفذ Commit أو Push أو Merge، ولم يتم تعديل ملفات Windows. قائمة الملفات وأحجامها معروضة في تقرير المحادثة النهائي؛ اعتماد الرفع ما زال مطلوبًا.
