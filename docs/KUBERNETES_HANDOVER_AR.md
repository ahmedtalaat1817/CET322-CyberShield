# CyberShield — تقرير تسليم Stage 3: Kubernetes
التاريخ: 16 ديسمبر 2026. الحالة: التنفيذ والاختبارات نجحوا، والاعتماد وCommit/Push لسه مطلوبين.

## النتيجة
موقع المعاينة من Windows: http://192.168.18.130:8081/
NodePort الحقيقي داخل Ubuntu: http://192.168.49.2:30100/
Deployment التطبيق حالتها 2/2 Ready، وPostgreSQL واحدة Ready، وPVC Bound. اختبارات المشروع الحالية: 50 passed في 1.24 ثانية دون تخطي.
التنفيذ كله داخل Ubuntu على VMware، والمجلد المستقل /home/a14/CET322-CyberShield-kubernetes على فرع kubernetes.
حفظت صور معاينة المتصفح كمخرجات تسليم، دون تعديل أدوات Windows أو ملفات التطبيق الأصلية.

## المصادر التي اتفتحت
- ملف الدكتور 1. CET322_Course_Project_0b5a8af291022f149e513d63b1dfc326(1).pdf، صفحة 3، من معاينة محادثة PROJECT في بروجكت ChatGPT.
- البرزنتيشن CET322_CyberShield_Phase1.pptx: محتوى الشرائح 6 و7. SHA256 النسخة المحلية: 1c6adbaf35159c28c848562f8a96bf57206bc6101c2bd763b22762fec1339eee.
- Lecture 5 — Kubernetes Under the Hood، 35 صفحة. SHA256: 6b083a2e5b2c5b0ec3c61b264c4b989c9a1e96dc9abba111ff8c274a38b9ce83.
- Lecture 5 Study Guide، من Sources بالبروجكت: صفحات 1–5 و14 اتعرضوا فعليًا، وليس ادعاءً بقراءة كل صفحاته.
- Lab 5 — Keeping the SUTech Exam Portal Online، خصوصًا الصفحات 3–10 و12–17. SHA256: a97deb9f724a4ac48b12855139535b160088ef25656c65d9fddb995c2b479127.
المصادر المرفوعة في ChatGPT اتراجعت من المعاينة، مش اعتمادًا على ادعاء محادثة أخرى بأنها راجعتها.
كل أوامر المنهج ومصادرها والإضافات الخاصة بالمشروع مفصولين في KUBERNETES_STUDY_GUIDE_AR.md.
اللاب مادة تعليمية استفدنا من مفاهيمها، مش تسليم بديل لمشروع CyberShield، ولم ننفذ cleanup الخاص به على الموارد الموجودة.

## مطابقة المطلوب الرسمي
| بند صفحة 3 Stage 3 | التنفيذ والدليل |
|---|---|
| تشغيل local cluster بـMinikube | الـProfile الموجود اتشغل، Node minikube Ready؛ final-environment.txt |
| Deployment بنسختين وService | webapp-deployment 2/2 وNodePort Service؛ YAML ولقطة الموارد |
| Self-Healing بحذف Pod | حذف Pod التطبيق ومتابعة UID البديلة؛ verification.json |
| Scaling من 2 إلى4 بأمر واحد | kubectl scale deployment webapp-deployment --replicas=4؛ أربع Pods وأربع Service endpoints |
| حفظ YAML في المستودع | ملفات YAML جاهزة في نسخة فرع kubernetes المحلية؛ لم تُرفع بعد لأن Push يحتاج اعتمادًا |

تصميم الشرائح 6 و7 متحقق: صورة واحدة معاد استخدامها، نسختان ثم أربع، استبدال Pods، قاعدة واحدة بتخزين دائم، وقياسات فعلية.
ConfigMap وSecret وPVC واستبدال Database Pod تعليمات مشروعنا وتصميمه المعتمد المبني على المحاضرة واللاب، وليست إضافات ننسبها حرفيًا إلى صفحة 3.
لا يوجد تنفيذ Hybrid؛ قراءة بيانات VM وDocker حصلت من أدوات التحقق على Ubuntu فقط للمقارنة، والتطبيق داخل Kubernetes متصل بـpostgres-service فقط.

## البيئة والاحتفاظ بالموارد
Ubuntu 26.04.1 LTS؛ hostname docker-host؛ المستخدم a14؛ kernel 7.0.0-42-generic.
Minikube الفعلي 1.39.0، وkubectl client 1.37.3، وKubernetes server 1.37.0، وcontainerd داخل الـNode 2.3.4.
الـProfile السابق اسمه minikube وعمر الـNode 17 يومًا؛ تم تشغيله دون حذف أو إنشاء Cluster بديلة، وبنفس 2 CPU و4 GiB المحددين في إعداداته.
قبل إضافة الموارد: جردنا Namespaces وDeployments وServices وPVCs؛ الموجود موارد النظام، ولا توجد workloads أو PVCs للابات في القائمة المراجعة.
اشتغلنا داخل Namespace جديدة cybershield. تم التأكد من بقاء UID لكل Deployment/DaemonSet/Service/PVC كان موجودًا قبل نشر المشروع.
لم نحذف Cluster أو Namespace أو PVC قديمة، ولم ننفذ prune أو cleanup شامل.
نشر VM على 80 ونشر Docker على8080 بقيا ready، بنفس بياناتهما. نسخة VM على فرع vm ونسخة Docker على فرع docker لم تتعدلا.

## Architecture Diagram
```mermaid
flowchart LR
    W["Windows browser"] -->|"Ubuntu :8081 TCP relay"| NP["Minikube NodePort :30100"]
    subgraph U["Ubuntu VM / VMware"]
        subgraph M["Existing Minikube single node"]
            CP["API Server / Scheduler / Controllers / etcd"]
            NP --> S["webapp-service"]
            D["Deployment replicas 2"] --> R["ReplicaSet"]
            R --> A["Flask Pod 1"]
            R --> B["Flask Pod 2"]
            S --> A
            S --> B
            A --> DS["postgres-service / ClusterIP"]
            B --> DS
            DS --> P["PostgreSQL Pod / replicas 1"]
            P --> PVC["PVC → local PV"]
            CM["ConfigMap"] -.-> A
            SEC["Secret"] -.-> A
            SEC -.-> P
        end
        OLD["VM :80 and Docker :8080 preserved"]
    end
```
الـNode الواحدة تجمع أدوار Control Plane وWorker، كما في مثال Minikube التعليمي؛ ليست مقاومة لفقد الـNode أو الـVM كاملة.
scheduling وreplication لا يعوضان PostgreSQL replication أو Backup.

## الملفات
- deploy/kubernetes/postgres-config.yaml: ConfigMap للإعدادات غير السرية وbootstrap ونسخة schema.sql المطابقة.
- postgres-secret.example.yaml: placeholders فقط؛ لا يطبق على النشر الحقيقي.
- postgres-pvc.yaml: standard، RWO، 1Gi.
- postgres.yaml: Deployment بنسخة واحدة وRecreate، وService داخلية.
- webapp.yaml: Deployment بنسختين وService NodePort 30100.
- prepare.py: توليد أسرار مستقلة وحفظ baseline للمرحلتين السابقتين؛ الموجود محفوظ ولا يُستبدل.
- run_tests.py: تشغيل اختبارات التطبيق الحالية داخل Job منفصلة.
- verify.py: اختبارات Service وSelf-Healing وScaling وSQL وPVC والقياسات وحماية المراحل السابقة.
- measure_startup.py: قياس app فقط من0 إلى2 وإعادتها2 مع حفظ السجلات.
- expose_nodeport.py: توصيل TCP على Ubuntu فقط إلى NodePort الفعلية.
- deploy/kubernetes/README.md: خطوات التشغيل وإعادة التنفيذ.
- docs/KUBERNETES_STUDY_GUIDE_AR.md: شرح بالمصري ومصادر الأوامر وDemo يدوي وأسئلة مناقشة.
- docs/KUBERNETES_HANDOVER_AR.md: هذا التقرير؛ README.md وdocs/INDEX.md للفهرسة.
- docs/kubernetes-evidence/: صور المتصفح وسجل الاختبارات وJSON وSQL والقياسات والأحداث.

ملفات .local تحتوي أسرارًا وbaseline وPID التوصيل وJob JSON محلية؛ ليست مرشحة للرفع.
لم نغير app.py أو questions.py أو static أو templates أو schema.sql أو requirements أو الاختبارات الأصلية.
صورة التشغيل المعتمدة محملة من Docker إلى Minikube دون إعادة بناء: cybershield-app:docker-stage2.
هوية الصورة الأصلية sha256:b1a1f80a5cec8020993db48dd0adeee010dac6c00099302658a49c7f44b2d839؛ بصمات ملفات التطبيق داخل Pod مطابقة للمصدر المعتمد.

## الأوامر الرئيسية المنفذة
```bash
hostname
cat /etc/os-release
minikube version
kubectl version --client
minikube profile list -o json
minikube status -o json
kubectl config get-contexts
minikube start -p minikube --keep-context --alsologtostderr=false
minikube -p minikube kubectl -- get nodes -o wide
kubectl --context=minikube get deployments,statefulsets,daemonsets,pods,services,pvc -A -o wide
kubectl --context=minikube get pv,storageclass
git clone --branch kubernetes --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield-kubernetes
minikube -p minikube image load cybershield-app:docker-stage2
minikube -p minikube image load postgres:18.7-bookworm
minikube -p minikube image load cybershield-tests:docker-stage2
kubectl --context=minikube create namespace cybershield
kubectl --context=minikube -n cybershield create secret generic postgres-secret --from-file=admin_password=.local/admin_password --from-file=app_password=.local/app_password
kubectl --context=minikube apply -f deploy/kubernetes/postgres-config.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres-pvc.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres.yaml
kubectl --context=minikube apply -f deploy/kubernetes/webapp.yaml
kubectl --context=minikube -n cybershield rollout status deployment/postgres-deployment
kubectl --context=minikube -n cybershield rollout status deployment/webapp-deployment
kubectl --context=minikube apply -f .local/test-job.json
kubectl --context=minikube -n cybershield wait --for=condition=complete job/cybershield-tests --timeout=120s
kubectl --context=minikube -n cybershield logs job/cybershield-tests
python3 deploy/kubernetes/verify.py
python3 deploy/kubernetes/measure_startup.py
```
التهيئة الأولى والـbaseline وJob JSON حصلوا بأوامر Python مباشرة، ثم حفظنا helpers لإعادة نفس الخطوات؛ لم نعد توليد أسرار أو baseline بعد النشر.
commands.txt يسجل كل استدعاءات التحقق التفصيلية، ومنها أسماء Pods المحذوفة، وscale4 ثم2، وفحوص SQL والمصدر.
تعذر rg داخل Ubuntu في فلترة قائمة الصور؛ تم عرض القائمة كاملة بدل تثبيت أداة.
لم يتم تنفيذ Commit أو Push أو تغيير main أو vm أو docker.

## نتائج فعلية
- 50 اختبارًا نجحوا في 1.24 ثانية ضد PostgreSQL الحقيقية داخل Kubernetes Job، بدون تخطي.
- Chrome على Windows: Start Exam والأسئلة الخمسة وFinish Exam؛ النتيجة 5/5 و100% وsaved=true.
- HTTP على NodePort: حالات5/5 و0/5 و3/5 محفوظة. التصحيح على Flask دون كشف answer في API الأسئلة.
- عدد النتائج قبل اختبارات Pods=9، وبعدها=9، مع تطابق كامل لكل المعرفات والدرجات والإجمالي والتاريخ، واسترجاع9/9 عبر API.
- حذف Application Pod: UID القديمة خرجت، وPod جديدة Ready؛ الاستبدال3.160 ثانية؛30 عينة HTTP موزعة على NodePort وLAN relay، و0 نتيجة غير200.
- Scaling: من2 إلى4 بأمر واحد، جاهزين خلال3.093 ثانية. أربع endpoints جاهزة، وكل Pod استعلمت عن نفس PostgreSQL وبنفس حساب التطبيق وشافت9 سجلات.
- رجعنا2؛ استبدلنا كل Application Pods المتبقية بالتتابع وتأكدنا من البيانات بعد كل استبدال.
- استبدلنا PostgreSQL Pod: UID جديدة، ونفس PVC UID ونفس PV، والبيانات مطابقة.
- استبدال القاعدة أخذ6.802 ثانية، وخلال18 عينة مراقبة ظهر13 ردًا غير200/اتصالًا غير متاح. ده عدد عينات، مش13 ثانية توقف. PostgreSQL واحدة ففترة عدم الإتاحة متوقعة؛ PVC تحمي البيانات ولا توفر HA.
- Service UID ثابتة طوال الاختبارات.
- المرحلة السابقة VM: نفس PID15434 وNRestarts0 ونفس6 سجلات. Docker: نفس16 سجلًا. كلا المنفذين80 و8080 يرد ready.
- الحالة النهائية2 Application Pods Ready و1 PostgreSQL Pod Ready وPVC Bound وJob الاختبارات Completed.

## القياسات وحدود المقارنة
| القياس | النتيجة |
|---|---|
| app من0 إلى2 حتى HTTP ready مع Cluster/DB/صور جاهزين | 3.028 ثانية |
| الإعداد الأول حتى الجاهزية | 73.212 ثانية، يشمل خطأ تركيب Secret وتصحيحه؛ ليس قياس بدء نظيف |
| Self-Healing بعد حذف Pod واحدة | 3.160 ثانية |
| 2 إلى4 Application Pods | 3.093 ثانية |
| working set لأول App Pod في عينة نسختين | 32.85 MiB |
| working set لثاني App Pod | 33.41 MiB |
| working set لـPostgreSQL | 39.17 MiB |
| مجموع working set للـPods الثلاثة في العينة | حوالي105.43 MiB |
| حاوية Minikube عبر docker stats في عينة لاحقة | 1022 MiB من حد4GiB، تشمل مكونات الـCluster؛ ليست ذاكرة التطبيق وحده |
| PV/PVC الحجم المطلوب | 1Gi |
| الملفات الفعلية تحت PostgreSQL | 64192 KiB، حوالي62.69MiB |
| المساحة الحرة على Ubuntu وقت القياس | حوالي12GiB |
| ذاكرة Ubuntu الكلية المستخدمة وقت العينة | 2464MiB من7889MiB؛ تشمل VM وDocker وKubernetes وسطح المكتب |

الصور نفسها مشتركة بين Pods ولا نبني4 Images. cluster-images.txt يسجل صور containerd وأحجامها، وcluster-container-stats.json يسجل نطاق حاوية Minikube.
الذاكرة من Kubelet Summary API، workingSetBytes بعد15 ثانية بدون حمل مستخدم متعمد؛ health probes وعمليات Kubernetes الخلفية مستمرة. دي عينة واحدة وليست benchmark أو تجربة ضغط.
ما ينفعش نقارن working set لكل Pod مباشرة بRSS عملية VM أوsystemd MemoryCurrent أوحجم Image ونطلع حكم أداء. نطاق القياس وعدد النسخ وتكلفة Control Plane مختلفة.
الـ73.212 ثانية لا تشمل تحميل الصور أو تشغيل Cluster من التوقف. قياس3.028 ثوانٍ مخصص لبدء التطبيق بعد تجهيز باقي البيئة.

## مجهود الأربع نسخ
أمر واحد: kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=4.
العدد4 إجمالي، وليس4 إضافية كما في تجربة VM/Docker السابقة. لا Image أوDB أوPVC أوVM جديدة. Service اختارت النسخ الأربع عبر labels وEndpointSlices.
لم نقس وقت تعلم Kubernetes أو كتابة YAML بالدقائق؛ القياس لأمر التوسع بعد تجهيز النشر.
رجعنا العدد2 في نهاية التحقق، وقياس startup الإضافي انتهى هو كمان بنسختين.

## المشكلة التي ظهرت وقرار الإصلاح
تركيب Secret في /run/secrets تعارض مع رمز ServiceAccount التلقائي عند /var/run/secrets/kubernetes.io/serviceaccount، فبداية التشغيل فشلت.
أضفنا automountServiceAccountToken:false في Pods التطبيق والقاعدة لأنها لا تستخدم Kubernetes API؛ لا تعديل في الصورة أو Flask أوصلاحيات Cluster.
حفظنا initial-mount-events.txt كما هي. التعديلات صححت النشر، والفحص النهائي يوضح2/2 و1/1 Ready.
وصلة TCP على8081 اختيار إضافي للبيئة ذات شبكتين؛ لا تعدّل Nginx أوWindows أوخدمتي80/8080. العملية الخلفية يجب أن تظل شغالة أثناء العرض؛ ملفrelay.pid محلي فقط. لا يوجد ادعاء بأنها خدمة systemd تعمل بعد reboot.
لا يوجد Metrics Server جديد أو Ingress أو Hybrid أو إعداد PostgreSQL replication.

## الأدلة والتعليم والاعتماد
المذاكرة والـDemo اليدوي والأوامر وأسبابها في KUBERNETES_STUDY_GUIDE_AR.md.
الأدلة تشمل initial-mount-events.txt وstartup.json وapp-startup.json وpytest.txt وapi-cases.json وbefore-pod-tests.json وafter-self-healing.json وafter-all-app-replacements.json وafter-db-replacement.json وresults-select.txt وsource-integrity.json وverification.json وfinal-environment.txt وصور البداية والامتحان والنتيجة.
لم نختبر فقد الـNode أوالقرص أوdelete Cluster أواستعادةBackup؛ ولم نكرر انتظار120 ثانية في المتصفح لهذه المرحلة.
الـPod replacement اختبار استمرارية فعلية، وليس Mock Database.
بند Kubernetes فيrubric المنقول4 درجات؛ لا ندعي حصول الفريق عليها قبل التقييم.
التنفيذ المحلي جاهز للمراجعة؛ رفع YAML إلى GitHub يظل متبقيًا لحين الموافقة الصريحة علىCommit وPush. لا انتقال إلىHybrid دون تعليمات جديدة.

## استكمال بعد إغلاق Ubuntu وإعادة تشغيله

تمت مراجعة الملفات الـ29 التي كانت مجهزة سابقًا دون إعادة التطبيق أو تجهيز قاعدة البيانات. تم ضبط هوية Git محليًا في هذا المستودع فقط باستخدام هوية حساب ahmedtalaat1817 من الـCommit الأساسي المعتمد، ولم يُنفذ Commit أو Push.
تم تشغيل Minikube الموجود بنفس PVC وPV، وتأكد بقاء النتائج التسعة بعد إغلاق Ubuntu. فحص الاستئناف المختصر أثبت استبدال Pod والتوسع2→4→2 واستبدال PostgreSQL Pod دون فقد نتائج. دليل الجولة الجديدة resume-20261216.json وresume-resources.txt.
قياس Self-Healing الجديد3.398 ثانية دون فشل HTTP في العينة، والتوسع2.784 ثانية. القياسات الخمسة الأصلية محفوظة ولم تُستبدل بقياسات الإقلاع. لم نكرر مجموعة50 اختبارًا؛ سجل نجاحها السابق محفوظ لأن الكود والصورة لم يتغيرا.
تم استكمال README التشغيل وروابط الفهرس وصور الأدلة السابقة، وفتح الموقع من Chrome بعد الاستئناف. خدمتا VM وDocker تعملان. لا حذف Cluster أو PVC أو بيانات، ولا تغيير بيئة Windows أو بدء Hybrid.
