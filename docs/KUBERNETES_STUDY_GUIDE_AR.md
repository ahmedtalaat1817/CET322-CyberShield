# CyberShield — Kubernetes Study Guide بالمصري
المكان: Ubuntu داخل VMware فقط. المجلد /home/a14/CET322-CyberShield-kubernetes، والفرع kubernetes.
الموقع للمراجعة من Windows: http://192.168.18.130:8081/ ؛ NodePort الحقيقي من Ubuntu: http://192.168.49.2:30100/.

## 1. مصادر اتفتحت فعلًا
- ملف الدكتور 1. CET322_Course_Project_0b5a8af291022f149e513d63b1dfc326(1).pdf، صفحة 3، من معاينة ملف محادثة PROJECT داخل بروجكت ChatGPT.
- البرزنتيشن CET322_CyberShield_Phase1.pptx، محتوى الشرائح 6 و7 من النسخة المحلية؛ النسختان في Downloads لهما نفس SHA256.
- Lecture 5 — Kubernetes Under the Hood، 35 صفحة؛ التركيز على 7–10 للـArchitecture و11–18 للمكونات و22–31 للإعداد والتنفيذ.
- Lecture 5 Study Guide، معاينة المشروع، صفحات 1–5 وصفحة 14 لجدول الأوامر. مش ادعاء بمراجعة كل صفحة في الدليل.
- Lab 5 — Keeping the SUTech Exam Portal Online؛ صفحات 3–5 للتشغيل والترتيب، 6 للاستبدال، 7–8 للتوسع، 8–9 و16–17 للتخزين، 10 للتشخيص.
المطلوب الرسمي في صفحة 3: Minikube وDeployment بنسختين وService وحذف Pod لإثبات الاستبدال والتوسع إلى أربع بأمر واحد وحفظ YAML في المستودع.
ConfigMap وSecret وPVC واختبار استبدال قاعدة البيانات ضمن تصميم مشروعنا وتعليمات صاحب المشروع ومفاهيم اللاب، وليست بنودًا إضافية ننسبها حرفيًا إلى صفحة 3.

## 2. الفكرة اللي تقولها للدكتور
أنا مستخدم نفس تطبيق Flask ونفس PostgreSQL Schema ونفس صورة Docker المعتمدة، لكن Kubernetes هو اللي بيحافظ على عدد نسخ التطبيق.
المتصفح يدخل إلى Service؛ والـService توصل الطلب إلى واحدة من الـPods الجاهزة.
التطبيق يكلم postgres-service بدل عنوان Pod متغير، والنتائج تتحفظ في PostgreSQL على PVC.
مفيش تعديل في الواجهة أو الأسئلة أو التصحيح، والاسم يفضل داخل الواجهة فقط.
Minikube عندنا Node واحدة تقوم بدور Control Plane وWorker معًا، زي مثال المحاضرة؛ ده تدريب محلي وليس Cluster يتحمل فقد الجهاز كله.

## 3. Architecture: مين بيعمل إيه؟
- Cluster: مجموعة Nodes تحت إدارة Kubernetes. عندنا Node واحدة اسمها minikube.
- Control Plane: طبقة الإدارة واتخاذ القرار، ومش معناها تطبيق Flask.
- API Server: باب إدارة الـCluster؛ kubectl يبعث له طلبات. بيتحقق من الطلب والصلاحيات، وباقي المكونات بتتعامل معاه.
- etcd: مخزن حالة وإعدادات Kubernetes. مش قاعدة نتائج الامتحان؛ النتائج في PostgreSQL.
- Scheduler: يختار Node للـPod اللي لسه ما اتحددش لها Node، حسب الموارد والقيود.
- Controller Manager: بيشغّل حلقات المراقبة والمطابقة. Deployment وReplicaSet controllers يحافظوا على الحالة المطلوبة.
- Worker: ينفذ تشغيل الـPods. في Minikube نفس الجهاز بيستضيف أدوار الإدارة والتنفيذ.
- Kubelet: وكيل على الـNode يتابع مواصفات الـPods ويطلب تشغيل الحاويات ويبلغ بالحالة ويشغل فحوص الصحة.
- Container Runtime: المشغّل الفعلي للحاويات؛ جوه Node الحالية containerd. Docker على Ubuntu بيشغّل حاوية Minikube نفسها.
- Kube-proxy: ينظم قواعد توجيه شبكة الـServices إلى الـPods. مش بيصحح الأسئلة ومش بيختار مكان Pod جديدة.
رحلة apply: kubectl → API Server → حفظ desired state في etcd؛ Controllers تنشئ الموارد؛ Scheduler يعيّن Node؛ Kubelet والـRuntime يشغّلوا الحاويات؛ Controllers تستمر في المطابقة.
شرح المحاضرة تبسيط تعليمي، مش كل الخطوات عملية واحدة متزامنة.

## 4. المكونات الأساسية
Pod: أصغر وحدة نشر؛ عندنا حاوية تطبيق واحدة داخل كل Application Pod.
Deployment: الوصف المطلوب للتطبيق، ومنها replicas: 2 وصورته والـlabels والإعدادات.
ReplicaSet: ينشئه الـDeployment تلقائيًا ويضمن عدد الـPods. مش محتاج تكتب ReplicaSet YAML بنفسك.
Pod بديلة لها UID واسم جديدان؛ العنوان ممكن يتغير، وإثبات الاستبدال الأساسي هو UID جديد، مش افتراض لازم IP مختلفة.
Service: عنوان واسم ثابتان طول ما نفس Service موجودة، واختيار الـPods يتم بالـselector المطابق للـlabels.
postgres-service نوعها ClusterIP داخلية فقط. webapp-service نوعها NodePort برقم 30100.
port=5000 هو منفذ Service داخل الـCluster؛ targetPort=5000 منفذ التطبيق داخل Pod؛ nodePort=30100 منفذ الـNode.
ConfigMap: إعدادات غير سرية زي DB_HOST وDB_PORT وDB_NAME وDB_USER، وكمان ملفات التهيئة غير السرية.
Secret: بيانات حساسة؛ Base64 ترميز وليس تشفير. الوصول الإداري يقدر يكشفها؛ ما نطبعش قيم Secret الحقيقية ولا نحطها في Git حتى Base64.
PV: التخزين الذي يوفره الـCluster. PVC: طلب التخزين الذي يربط التطبيق بـPV.
عندنا PVC باسم postgres-pvc، حجمه المطلوب 1Gi، نوع ReadWriteOnce وStorageClass standard، والـPV اتعملت تلقائيًا بآلية Minikube hostPath.
حذف Database Pod لا يحذف PVC، فالـPod البديلة تركب نفس التخزين. حذف PVC نفسه قد يحذف البيانات بسبب سياسة reclaim؛ مش هنحذفه في Demo.
التخزين محلي على Minikube Node، مش تخزين بعيد أو Backup أو PostgreSQL replication.

## 5. ملفات YAML: اقرأها إزاي؟
apiVersion يحدد نسخة API؛ kind نوع المورد؛ metadata الاسم والـNamespace والـlabels؛ spec الحالة المطلوبة؛ status يكتبها Kubernetes.
- postgres-config.yaml: ConfigMap واحدة. DB_HOST=postgres-service، والمنفذ 5432، واسم القاعدة والمستخدم. تضم init-db.sh ونسخة مطابقة من schema.sql للتهيئة.
- postgres-secret.example.yaml: مثال بعبارات REPLACE_LOCALLY_DO_NOT_COMMIT فقط. لا تطبقه على الـCluster الحقيقي.
- postgres-pvc.yaml: طلب 1Gi على standard. الكمية المطلوبة مش معناها إن الملفات مستخدمة 1Gi فعلًا.
- postgres.yaml: Deployment بنسخة واحدة وstrategy: Recreate، وService داخلية. Recreate تمنع تحديث Deployment من تشغيل نسختين من نفس قاعدة البيانات فوق نفس القرص في نفس الوقت؛ مش آلية replication.
- webapp.yaml: Deployment بنسختين وService NodePort. imagePullPolicy: Never عشان نستخدم الصورة المحلية المحملة فعلًا، مش نسحب صورة مختلفة من Registry.
selector.matchLabels لازم يطابق template.metadata.labels، وService.selector لازم يطابقهم.
valueFrom.configMapKeyRef يقرأ إعدادًا؛ secret volume يركب ملفات كلمات المرور؛ entrypoint الموجود في الصورة يبني DATABASE_URL وقت التشغيل.
volumes تعرف مصدر التخزين؛ volumeMounts تحدد مكان ظهوره في الحاوية. PG18 يخزن داخل /var/lib/postgresql/18/docker، فالـPVC مركبة على /var/lib/postgresql.
requests طلب الموارد للـScheduler؛ limits حدود الاستهلاك. التطبيق requests 100m و64Mi، والحد 500m و256Mi؛ PostgreSQL requests 100m و128Mi، والحد 1 CPU و512Mi.
readinessProbe تستخدم /health/ready؛ الـService ترسل إلى الجاهز. livenessProbe تستخدم /health/live، ولا تعتمد على جاهزية PostgreSQL.
automountServiceAccountToken: false لأن التطبيق لا يحتاج Kubernetes API؛ منع كمان تعارض المسار /run/secrets مع تركيب رمز الحساب الافتراضي. ده إضافة خاصة بالنشر، مش تعديل Flask.

## 6. أوامر المنهج ومصادرها
الأوامر هنا تتكتب داخل Ubuntu؛ مش PowerShell ولا Terminal داخل حاوية مختلفة.

| الأمر | معناه ومصدره |
|---|---|
| minikube start --driver=docker | بدء الـCluster، Lecture ص25 وLab ص3 |
| minikube status | حالة التشغيل، نفس المصدر |
| kubectl get node / get node -o wide | حالة وعنوان الـNode، Lecture ص25 و31، Study Guide ص14 |
| kubectl apply -f FILE | إرسال desired state، Lecture ص30 وStudy Guide ص14 وLab ص4 |
| kubectl get all | عرض موارد التشغيل الأساسية؛ مش كل موارد Kubernetes، Lecture ص31 والدليل ص14 |
| kubectl get pod / get pod -o wide | حالة الـPods وعناوينها، Lecture ص31 وLab ص6–7 |
| kubectl get pod -w | مراقبة التغييرات؛ Ctrl+C يوقف المراقبة فقط، Lab ص4 و6 |
| kubectl get svc | عرض Services، Study Guide ص14 |
| kubectl get configmap / get secret | أسماء وبيانات وصفية فقط في الاستخدام ده، Lecture ص31 والدليل ص14 |
| kubectl describe pod NAME | تفاصيل وأحداث وتشخيص، Lecture ص31 وLab ص4 |
| kubectl describe service NAME | selector وports وEndpoints، Lecture ص31 وLab ص6–7 |
| kubectl logs POD / logs POD -f | سجلات أو متابعة حية، Lecture ص31 والدليل ص14 |
| kubectl delete pod NAME | حذف Pod للمشروع لاختبار الاستبدال، Lab ص6 و8 |
| kubectl scale deployment NAME --replicas=4 | تغيير العدد بأمر واحد؛ Lab ص7 تشرح 3، وصفحة 11 فيها 4، ومشروعنا يطلب 4 |
| kubectl get pvc | فحص التخزين، Lab ص9 |
| minikube ip / minikube service NAME | عنوان الوصول، Lecture ص30–31 وLab ص5 |
| kubectl rollout restart deployment NAME | إعادة نشر Pods، مذكور في Lab ص8 كخطوة علاجية؛ مش مطلوب تنفذه بدل اختبار delete |
أسماء الموارد و-n cybershield و--context=minikube إضافات عزل للمشروع، حتى لو صيغة الأمر الأساسية من المنهج.
اللّاب يشرح فك Base64 لبيانات تعليمية؛ لم نفك أو نطبع كلمة مرور المشروع. استخدم قيمة تدريبية فقط لو هتشرح الترميز.

## 7. أوامر وإعدادات إضافية للمشروع
دي إضافات، مش بندّعي إنها كلها مذكورة في صفحات المنهج:
- hostname وwhoami وcat /etc/os-release وfree -m وdf -h: إثبات الجهاز وقياس موارد Ubuntu؛ الأرقام تخص نطاق كل أمر.
- minikube version وkubectl version --client وminikube profile list -o json: جرد الموجود قبل التشغيل.
- minikube start -p minikube --keep-context --alsologtostderr=false: تشغيل الـProfile القديم دون حذفه أو تغيير موارده. لم نعمل Cluster جديدة.
- minikube -p minikube kubectl -- ...: مشغّل kubectl التابع للـProfile استُخدم في الجرد الأول؛ الأوامر المعتادة بعدها kubectl --context=minikube.
- kubectl config get-contexts: مراجعة وجهة الأوامر، وليس تغيير main أو فروع Git.
- git ls-remote وgit clone --branch kubernetes --single-branch: التحقق وإنشاء مجلد مستقل بدل تغيير فرع مجلد VM أو Docker.
- minikube image load IMAGE وminikube image ls: تحميل الصور المحلية المعتمدة إلى Runtime الخاص بالـNode. لم نعد بناء التطبيق.
- kubectl create namespace cybershield: عزل الموارد عن اللابات.
- kubectl create secret generic ... --from-file: إدخال أسرار من ملفات محلية دون وضع قيمها في سطر الأوامر أو YAML منشور.
- kubectl rollout status وkubectl wait: انتظار جاهزية فعلية أو اكتمال اختبار، بدل اعتبار وجود المورد دليل نجاح.
- kubectl get ... -o json و-o jsonpath و-l: قراءة دقيقة واختيار موارد المشروع في التحقق. الـlabels دي مش صلاحيات أمنية.
- kubectl get endpointslices: دليل عناوين النسخ الأربع الجاهزة خلف Service، باستخدام API الحديث.
- kubectl exec POD -- COMMAND: أوامر داخل حاوية المشروع لقراءة SQL والتحقق من نفس قاعدة البيانات وبصمات المصدر.
- kubectl get --raw /api/v1/nodes/minikube/proxy/stats/summary: قراءة ذاكرة Kubelet الموجودة؛ لم نثبت metrics-server.
- minikube ssh -- sudo crictl images: عرض صور Runtime داخل Node؛ operator command وليس أمرًا داخل Flask.
- docker stats minikube وdocker image inspect: قراءة ذاكرة حاوية الـCluster وهوية الصورة؛ لا يشغّلان مرحلة Docker جديدة.
- python3 -m py_compile: فحص تركيب أدواتنا؛ مش بديل للاختبارات الوظيفية.
- curl: فحص HTTP من Ubuntu. psql وSELECT: إثبات صفوف PostgreSQL الحقيقية.
- Job الاختبارات وprepare.py وrun_tests.py وverify.py وmeasure_startup.py: أدوات إضافية لتكرار الاختبارات والقياسات؛ لا تغيّر التطبيق.
- expose_nodeport.py: توصيل TCP على Ubuntu من 8081 إلى NodePort الحقيقي. ضروري في هذه الشبكة لأن Windows لا يصل تلقائيًا إلى شبكة Docker الداخلية 192.168.49.0/24. ليس Ingress ولا LoadBalancer ولا جزءًا من التصحيح.
التوصيل يمر إلى NodePort ثم Service، مش إلى Pod واحدة مباشرة؛ لذلك تغيير Pod لا يغير عنوان المتصفح.
ملف commands.txt يحتوي الاستدعاءات التفصيلية للقياس الآلي. محتوى SQL الآمن موجود في verify.py وresults-select.txt.

## 8. تجهيز وتشغيل يدوي مفهوم
لأول تجهيز فقط بعد فحص عدم وجود Namespace للمشروع، ومن داخل مجلد المشروع:
```bash
minikube start -p minikube --keep-context
minikube status
kubectl --context=minikube get node -o wide
minikube image load cybershield-app:docker-stage2
minikube image load postgres:18.7-bookworm
/home/a14/CET322-CyberShield/.venv/bin/python deploy/kubernetes/prepare.py
kubectl --context=minikube create namespace cybershield
kubectl --context=minikube -n cybershield create secret generic postgres-secret --from-file=admin_password=.local/admin_password --from-file=app_password=.local/app_password
kubectl --context=minikube apply -f deploy/kubernetes/postgres-config.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres-pvc.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres.yaml
kubectl --context=minikube apply -f deploy/kubernetes/webapp.yaml
kubectl --context=minikube -n cybershield rollout status deployment/postgres-deployment
kubectl --context=minikube -n cybershield rollout status deployment/webapp-deployment
```
لا تطبق المجلد كله باستخدام apply -f deploy/kubernetes/؛ لأنه يحتوي Secret مثالًا غير حقيقي.
لا تعيد توليد أسرار قاعدة مهيأة. الموجود الآن جاهز، فمش محتاج تعيد خطوات الإنشاء دي في Demo.
المساعد prepare يعمل قراءة baseline للمرحلتين السابقتين باستخدام بيئة VM الموجودة، ولا يغير بياناتهما.

## 9. Demo تنفذه بنفسك
ابدأ من Ubuntu Terminal:
```bash
cd /home/a14/CET322-CyberShield-kubernetes
kubectl --context=minikube get node -o wide
kubectl --context=minikube -n cybershield get all
kubectl --context=minikube -n cybershield get pvc
kubectl --context=minikube -n cybershield get configmap
kubectl --context=minikube -n cybershield get secret
kubectl --context=minikube -n cybershield describe service webapp-service
```
اشرح Deployment 2/2 وReplicaSet وService وPVC Bound. افتح 8081 من Windows وحل الاختبار، ثم اعرض السجل:
```bash
kubectl --context=minikube -n cybershield exec deployment/postgres-deployment -- psql -U cybershield_admin -d cybershield -c "SELECT id,score,total,created_at FROM quiz_results ORDER BY created_at DESC;"
```
ده حساب إدارة داخل حاوية القاعدة للشرح، وليس حساب التطبيق.

افتح Terminal A للمراقبة:
```bash
kubectl --context=minikube -n cybershield get pod -o wide -w
```
في Terminal B اختار اسم Pod شغالة تحمل label app=webapp، ثم اكتب الاسم مكان NAME؛ لا تكتب NAME حرفيًا:
```bash
kubectl --context=minikube -n cybershield delete pod NAME
```
ورّي الاسم وUID الجديد، ونفس Service، والنتيجة المحفوظة. بعد كده:
```bash
kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=4
kubectl --context=minikube -n cybershield get pod -o wide
kubectl --context=minikube -n cybershield get endpointslices -l kubernetes.io/service-name=webapp-service
kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=2
```
لشرح التخزين، سجل صفوف SQL واسم PVC، واحذف اسم PostgreSQL Pod الفعلية فقط، وانتظر البديلة ثم أعد SELECT:
```bash
kubectl --context=minikube -n cybershield get pod -l app=postgres
kubectl --context=minikube -n cybershield delete pod DATABASE_POD_NAME
kubectl --context=minikube -n cybershield get pvc
kubectl --context=minikube -n cybershield rollout status deployment/postgres-deployment
```
أثناء استبدال PostgreSQL الوحيدة ممكن الموقع يقول التخزين غير متاح؛ انتظر الجاهزية. البيانات يجب أن تبقى، لكن نسخة واحدة ليست HA.
ختم العرض بفحص http://192.168.18.130/ وhttp://192.168.18.130:8080/ لتثبت المرحلتين السابقتين شغالين.
لا تنفذ cleanup الموجود في اللاب على الـCluster المشترك، ولا delete -f . أو delete pvc أو minikube delete.

## 10. أسئلة مناقشة متوقعة
س: ليه Kubernetes بدل تشغيل Container بإيدي؟ ج: هنا عندي desired state ومراقبة واستبدال Pods وتوسع بأمر واحد.
س: مين بيعمل Self-Healing؟ ج: Controllers وReplicaSet يحافظوا على العدد، والـScheduler وKubelet والـRuntime يكملوا التعيين والتشغيل؛ مش kube-proxy.
س: لو Container وقفت داخل Pod؟ ج: Kubelet قد يعيد تشغيل الحاوية حسب restartPolicy. حذف Pod تحت Deployment ينشئ Pod جديدة بـUID جديد.
س: ليه مش بنكلم Pod IP؟ ج: مؤقتة؛ Service اسم وعنوان ثابتان يختاران Pods الجاهزة.
س: replicas:4 معناها أربع VMs؟ ج: لا، أربع Application Pods على Node واحدة في تجربتنا.
س: etcd فيها درجات الامتحان؟ ج: لا، درجاتنا في PostgreSQL/PVC؛ etcd لحالة Kubernetes.
س: Secret مشفر؟ ج: Base64 مش تشفير. لا ننشر السر حتى Base64، وإدارة صلاحيات الوصول مهمة.
س: PVC تضمن عدم ضياع البيانات عند حذف Cluster أو تلف القرص؟ ج: لا؛ اختبرنا استبدال Pods فقط. التخزين المحلي ليس Backup.
س: ليه PostgreSQL واحدة؟ ج: التصميم المعتمد واللاب للتبسيط؛ لا نساويها بقاعدة إنتاج عالية الإتاحة.
س: لو خلّيت PostgreSQL replicas=2؟ ج: ده لا يجهز replication تلقائيًا، وممكن يسبب تعارض قرص. عشان كده ما عملناش كده.
س: إيه فرق self-healing وscaling؟ ج: الأولى ترجع العدد المطلوب بعد فشل، والثانية تغيّر العدد المطلوب.
س: لو YAML مكتوب فيها 2 وأنا عملت scale إلى4 وبعدين apply؟ ج: الملف يعيد الحالة المطلوبة إلى2؛ ده سلوك مطلوب نكون فاهمينه.
س: ليه في 8081 وكمان30100؟ ج: 30100 NodePort جوه شبكة Minikube؛8081 توصيل LAN على Ubuntu عشان متصفح Windows، بدون تعديل Windows.
س: صورة التطبيق اتغيرت؟ ج: استخدمنا cybershield-app:docker-stage2 المعتمدة، محملة محليًا، مع مطابقة بصمات الملفات. لا إعادة بناء ولا تعديل كود.
س: الأداء أحسن منVM؟ ج: لا نقرر من عينة واحدة؛ أدوات القياس ونطاقها مختلفان وعدد النسخ والـcontrol-plane overhead مختلفان.
