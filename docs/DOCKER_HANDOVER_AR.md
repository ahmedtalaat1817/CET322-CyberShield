# CyberShield — تقرير تسليم Stage 2: Docker
التاريخ: 16 ديسمبر 2026. الحالة: التنفيذ الفني والاختبارات اكتملوا، بدون Commit أو Push.

## النتيجة وبيئة التنفيذ
الموقع: http://192.168.18.130:8080/
كل عمليات Git والبناء وتشغيل الحاويات والاختبارات وقاعدة البيانات تمت داخل Ubuntu على VMware.
التحقق الفعلي: hostname=docker-host، المستخدم a14، Ubuntu 26.04.1 LTS، kernel 7.0.0-42-generic.
Docker client/server 29.1.3؛ Compose 2.40.3. لم يتم تثبيت Docker أو WSL أو أدوات على Windows.
المتصفح على Windows استُخدم للاختبار والتصوير فقط؛ ملفات التطبيق الأصلية على Windows لم تتعدل.
صور وأوراق التسليم المنسوخة إلى output/docker-stage2 خارج مجلد التطبيق الأساسي هي مخرجات للمراجعة، وليست نسخة تشغيل Windows.

المستودع ahmedtalaat1817/CET322-CyberShield؛ المجلد المستقل /home/a14/CET322-CyberShield-docker؛ الفرع docker.
نقطة البداية c3c505818b25a308691bc2eb5138ba578232a123، وهي نسخة main المعتمدة عند الفحص.
مجلد VM الأصلي فضل على فرع vm عند 65b6633059ff416e2540e6b6db48359fe35d84ff، ونظيف بدون تغييرات.

## المتطلبات وقرارات التنفيذ
المتطلبات المنقولة من صاحب المشروع: Dockerfile وصورة وحاويتان منفصلتان للتطبيق وPostgreSQL، شبكة مشتركة وVolume واستمرارية واختبارات وتوثيق.
استخدام Compose والصورة python:3.12-slim-bookworm وصورة postgres:18.7-bookworm، والحساب غير الإداري والـsecrets والـhealthchecks والملفات المساعدة اختيارات تنفيذية.
ملف المشروع الرسمي لم يُفتح في هذه الجلسة؛ لا ننسب أرقام صفحات أو موافقات إضافية إليه.
نفس Frontend وBackend والأسئلة الخمسة ومنطق التصحيح وschema.sql والمتطلبات والاختبارات المعتمدة دون تعديل.
Python داخل الصورة 3.12.16؛ نسخة Python الأصلية على VM لم تتغير.

## Architecture Diagram
```mermaid
flowchart LR
    W["Windows Chrome"] -->|"VM IP :8080"| A["app container / Waitress + Flask :5000"]
    subgraph U["Ubuntu VM / VMware — docker-host"]
        subgraph D["cybershield_docker_net"]
            A -->|"db:5432"| P["PostgreSQL container"]
        end
        P --> V[("cybershield_docker_pgdata")]
        N["Existing VM Nginx :80"] --> F["Existing VM Flask :5000"]
        F --> Q[("Existing VM PostgreSQL :5432")]
    end
```
مرحلة Docker لها شبكة وVolume وكلمات مرور مستقلة. قاعدة Docker لا تنشر منفذًا على الجهاز.
خدمة VM وقاعدتها ليستا جزءًا من شبكة Docker الجديدة.

## شرح المصطلحات والملفات
- Dockerfile: وصف خطوات صنع الصورة، من Python والمتطلبات حتى نسخ التطبيق وتشغيله بالمستخدم 10001.
- Image: قالب قابل لإعادة الاستخدام؛ صورة التطبيق cybershield-app:docker-stage2.
- Container: نسخة شغالة من الصورة؛ app وdb منفصلان، والاختبارات لها صورة منفصلة.
- Network: شبكة bridge باسم cybershield_docker_net، واسم الخدمة db بيتحل لعنوان قاعدة Docker.
- Volume: cybershield_docker_pgdata بيحفظ بيانات PostgreSQL خارج الطبقة المؤقتة للحاوية.
- Compose: compose.yaml بيجمع إعدادات الخدمات والشبكة والـVolume والأسرار والـhealthchecks.
- .dockerignore: قائمة سماح لملفات البناء؛ يمنع Git والبيئة المحلية والأسرار والتقارير من دخول سياق البناء.
- deploy/docker/entrypoint.py: يقرأ سر التطبيق ويكوّن DATABASE_URL وقت التشغيل؛ مش تعديل في app.py.
- init-db.sh: تهيئة أول مرة فقط، وإنشاء مالك NOLOGIN ومستخدم تطبيق محدود SELECT/INSERT وتطبيق schema.sql الأصلي.
- prepare.py: توليد أسرار عشوائية مستقلة دون طباعتها؛ يحافظ على الملفات الموجودة.
- capture_baseline.py: تسجيل حالة VM وموارد Docker قبل التنفيذ للمقارنة؛ يعتمد على بيئة Python الموجودة لمرحلة VM للقراءة فقط.
- verify.py: اختبارات HTTP وSQL والاستمرارية والقياسات والأربع نسخ وحماية الموارد القديمة.
- deploy/docker/README.md: خطوات التشغيل وإعادة التنفيذ وحدود القياسات.
- README.md وdocs/INDEX.md: روابط مرحلة Docker وتمييز التوثيق التاريخي.
- docs/docker-evidence/: الأدلة الأولية؛ المجلد final/ يحتوي الجولة النهائية بعد إصلاح الإيقاف.
- docs/DOCKER_HANDOVER_AR.md: هذا التقرير.

## الأسرار وقاعدة البيانات
سر مدير قاعدة Docker وسر مستخدم التطبيق منفصلان عن أسرار مرحلة VM، وموجودان محليًا فقط داخل .local/docker-secrets.
Compose يركب فقط ملفات الأسرار الممنوحة لكل حاوية. حساب التطبيق لا يملك صلاحيات المدير أو إنشاء/حذف/تعديل الجداول والصفوف؛ الاختبار الحقيقي للصلاحيات نجح.
مجلدا الأسرار المحليان بصلاحية 0700؛ الملفات 0444 حتى يستطيع مستخدم الحاوية 10001 قراءتها بعد bind mount. الحماية على الجهاز تعتمد على منع عبور المجلد، وroot/مسؤول Docker موثوقان.
Compose secrets المحلية ليست مخزن أسرار مشفرًا. كلمات المرور لم تدخل Dockerfile أو image build args أو بيئة Docker المعلنة أو Git أو التقرير.
DATABASE_URL يُكوَّن داخل العملية فقط، والتصحيح والحفظ بنفس الاستعلامات المعلّمة المعتمدة.
اسم المستخدم بقي داخل الواجهة ولم يُرسل أو يُخزن في PostgreSQL.

Volume PostgreSQL 18 مركّب على /var/lib/postgresql، والمسار الفعلي PGDATA=/var/lib/postgresql/18/docker.
التهيئة تحصل عند Volume فارغ فقط؛ لا تغير سر قاعدة مهيأة ولا تحذف الـVolume.

## الأوامر الرئيسية
```bash
hostname
cat /etc/os-release
docker version
docker compose version
docker ps -a
docker image ls
docker network ls
docker volume ls
git clone --branch docker --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield-docker
cd /home/a14/CET322-CyberShield-docker
python3 deploy/docker/prepare.py
/home/a14/CET322-CyberShield/.venv/bin/python deploy/docker/capture_baseline.py
COMPOSE_BAKE=false docker compose build app
docker compose up -d --wait --wait-timeout 120 app db
COMPOSE_BAKE=false docker compose --profile test build tests
docker compose --profile test run --rm --no-deps tests
python3 deploy/docker/verify.py
docker compose --profile scale up -d --no-deps --scale copy=4 copy
docker compose --profile scale stop copy
DOCKER_EVIDENCE_DIR=docs/docker-evidence/final python3 deploy/docker/verify.py
```
لقطة baseline الأولى اتعملت فعليًا بأوامر Python مباشرة قبل البناء؛ helper المحفوظ يعيد نفس الإجراء للمرة القادمة، ولم يُعد التقاط baseline بعد إنشاء الموارد.
أمر scale اتنفذ داخل verify.py، وليس اختبارًا منفصلًا وهميًا. ملف commands.txt يحفظ أوامر الجولة التفصيلية.
تصحيح الإيقاف أعاد بناء الصورة وأعاد إنشاء حاويات التطبيق الخاصة بهذه المرحلة فقط؛ قاعدة Docker والـVolume لم يُحذفا.
اختبارات pytest استخدمت حاوية اختبار مؤقتة تم حذفها تلقائيًا بعد انتهاء عملها؛ لم تُحذف أي موارد كانت موجودة قبل بدء المرحلة.

## الاختبارات الفعلية
| الاختبار | النتيجة |
|---|---|
| حالة الحاويتين | app وdb healthy داخل Ubuntu |
| اختبارات التطبيق والقاعدة الحالية | 50 passed في 0.72 ثانية، بدون تخطي، ضد PostgreSQL الحقيقي |
| Chrome على Windows | Start Exam والأسئلة الخمسة وFinish Exam؛ نتيجة 5/5 و100% وsaved |
| HTTP الفعلي للحاوية | 5/5 و0/5 و3/5 و2/5 بإجابات ناقصة و0/5 بدون إجابات؛ كلها saved=true وHTTP 201 |
| بيانات غير صحيحة | HTTP 400، وعدد السجلات لم يتغير |
| Docker Network | db DNS=172.18.0.2؛ عنوان PostgreSQL الفعلي مطابق؛ المستخدم cybershield_app |
| SQL | 16 سجلًا فعليًا قبل الجولة النهائية لإعادة التشغيل |
| إعادة تشغيل app وdb | نفس الـ16 سجلًا بكل القيم ونفس الـVolume؛ استرجاع 16 مرجعًا نجح |
| إيقاف التطبيق | 8080 غير متاح؛ خدمة VM فضلت ready؛ رجع Docker بعد start |
| أربع نسخ إضافية | شغالة وقادرة على قراءة نفس القاعدة؛ اتوقفت طبيعيًا بكود 0 |
| VM الأصلية | نفس PID=15434 وNRestarts=0، ونفس الست نتائج دون تغيير |
| الموارد السابقة | حاويتا hello-world وMinikube وحالتهما وتوقيتهما وصورهما والشبكات والـVolumes القديمة محفوظة |
| سلامة التطبيق | بصمات ملفات الصورة مطابقة للمصدر؛ git diff يؤكد عدم تغيير التطبيق والواجهة والـSchema |
| الحالة النهائية | Docker وVM كلاهما ready؛ نسخ scale الأربع متوقفة ومحفوظة |

أدلة SQL ناتجة عن استعلام حقيقي داخل حاوية التطبيق ضد حاوية db، مش Mock Database.
لم نختبر reboot للجهاز أو فقد القرص أو استعادة Backup أو إعادة إنشاء حاوية PostgreSQL؛ إثبات الاستمرارية هنا هو restart مع الـVolume.
اختبار انتهاء الدقيقتين كاملًا في المتصفح لم يُكرر لهذه المرحلة؛ الإجابات الناقصة اتختبرت على HTTP الفعلي وتتحسب غلط.

## القياسات النهائية
المصدر docs/docker-evidence/final/verification.json، بتاريخ 16 ديسمبر 00:51:11 بتوقيت القاهرة.
عينة واحدة بعد خمول 10 ثواني، وليست متوسط benchmark أو قياس تحميل الصور الأول.
| القياس | النتيجة |
|---|---|
| start للتطبيق الموجود حتى HTTP ready | 3.984 ثانية |
| restart الحاويتين حتى HTTP ready | 1.236 ثانية |
| ذاكرة التطبيق عبر docker stats | 32.81 MiB |
| ذاكرة PostgreSQL عبر docker stats | 24.18 MiB |
| صورة التطبيق حسب docker image ls | 212 MB تقريبًا |
| صورة PostgreSQL حسب docker image ls | 656 MB تقريبًا |
| صورة الاختبارات | 231 MB تقريبًا، منفصلة عن runtime |
| بيانات Volume | 64192 KiB، حوالي 62.69 MiB |
| ذاكرة VM الكلية وقت العينة | 1711 MiB من 7889 MiB؛ تشمل سطح المكتب وDocker وخدمة VM |
| المساحة المتاحة على الجهاز | 13 GiB حسب df المقرب |

image inspect حفظ Size=51746644 للتطبيق و163657131 لـPostgreSQL؛ دي قراءة مختلفة عن عرض image ls في مخزن Docker الحالي. لا نعتبر أي مجموع لها مساحة قرص فريدة، لأن الطبقات ممكن تكون مشتركة. دليل docker system df الكامل محفوظ.
زمن تحميل الصور وبنائها أول مرة لم يُقَس بساعة مستقلة، فلا ندعي له رقمًا.

## تشغيل أربع نسخ والمجهود
الأمر الواحد بعد تجهيز Compose: docker compose --profile scale up -d --no-deps --scale copy=4 copy.
الأربع نسخ الإضافية بقت HTTP-ready خلال 2.152 ثانية. أقصى عدد تطبيقات Docker كان خمسة مع الخدمة المنشورة الأصلية، بالإضافة لحاوية db.
كل نسخة استخدمت نفس الصورة والشبكة وقاعدة المرحلة والـVolume، من غير VM أو بيئة Python أو Image أو قاعدة أو Volume جديد.
احتاج الأمر فتح منافذ host ديناميكية على loopback فقط؛ مفيش تغيير Nginx أو load balancer.
ذاكرة النسخ: 32.24 و32.24 و32.47 و32.01 MiB حسب docker stats.
19 فحصًا لخدمة VM والمنفذ 8080 نجحوا أثناء فترة العينة؛ السجلات فضلت مطابقة بعدها.
وقت تجهيز السكريبت/Compose نفسه لم يُقَس؛ القياس لأمر التشغيل بعد التجهيز، وليس لأربع VMs أو توزيع أحمال.

## المشكلات وقرارات الإصلاح
التحميل الأول لصورة PostgreSQL كان بطيئًا. ظهر تحذير buildx/Bake، لكن Docker الموجود نجح بدون تثبيت إضافات؛ الأوامر الموثقة تضبط COMPOSE_BAKE=false.
في الجولة الأولى، Docker أوقف حاويات Waitress بعد انتهاء مهلة SIGTERM وظهر exit 137.
اتعدل Dockerfile بإضافة STOPSIGNAL SIGINT دون تعديل كود التطبيق؛ الجولة النهائية أثبتت خروج الأربع نسخ بكود 0 وOOMKilled=false.
حُفظت أدلة الجولة الأولى كما هي للتوضيح؛ نتائج التسليم النهائية في final/.
مفيش عائق تشغيل معروف حاليًا، مع حدود الاختبار المذكورة أعلاه.

## الأدلة والاعتماد
صور حقيقية: start-screen.jpg وexam-screen.jpg وsaved-result-5-of-5.jpg.
pytest.txt وenvironment.txt يثبتان الاختبارات وإصدارات التنفيذ. final/api-cases.json وresults-select.txt وbefore-restart.json وafter-restart.json يثبتان التصحيح والحفظ والاستمرارية.
final/source-integrity.json وverification.json يثبتان سلامة الكود والموارد والقياسات.
لا يوجد Commit أو Push أو Merge لهذه المرحلة. main وvm لم يتغيرا؛ التعديلات محلية على فرع docker فقط.
لم نبدأ Kubernetes أو Hybrid. يلزم اعتماد صاحب المشروع والـProject Manager، وموافقة منفصلة قبل Commit وPush.
بند Docker في rubric المنقول 3 درجات؛ الاختبارات دليل تنفيذ، وليست ادعاءً بالحصول على الدرجة قبل التقييم.

## مراجع قرارات الإعداد
- [PostgreSQL official image: PG18 volume and initialization](https://hub.docker.com/_/postgres)
- [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
- [Compose startup and health checks](https://docs.docker.com/compose/how-tos/startup-order/)
