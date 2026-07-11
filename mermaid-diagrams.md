# مخططات المشروع — Moving Object Detector & Tracker

انسخ كل مخطط على حدة والصقه في [Mermaid Live Editor](https://mermaid.live).

---

## 1. نظرة عامة على النظام

```mermaid
flowchart TB
    subgraph INPUT["مصادر الإدخال"]
        CAM["كاميرا مباشرة"]
        VID["ملف فيديو"]
    end

    subgraph CORE["النواة"]
        MAIN["نقطة التشغيل الرئيسية"]
        CFG["الإعدادات المركزية"]
    end

    subgraph DETECT["اكتشاف الأجسام"]
        YOLO["اكتشاف ذكي — YOLO"]
        MOTION["اكتشاف حركة — خلفية متحركة"]
    end

    subgraph ANALYZE["تحليل الخصائص"]
        COLOR["اللون السائد"]
        SHAPE["تصنيف الشكل"]
        HU["بصمة الشكل الهندسي"]
    end

    subgraph TRACK["تتبع متعدد الأجسام"]
        KALMAN["تنبؤ الموقع — Kalman"]
        HUNG["ربط الاكتشافات — Hungarian"]
        LIFE["إدارة دورة حياة المسار"]
    end

    subgraph OUTPUT["المخرجات"]
        WIN["نافذة عرض مباشر"]
        REC["تسجيل فيديو"]
        SNAP["لقطات شاشة"]
    end

    CAM --> MAIN
    VID --> MAIN
    CFG -.-> MAIN
    MAIN --> YOLO
    MAIN --> MOTION
    YOLO --> ANALYZE
    MOTION --> ANALYZE
    ANALYZE --> TRACK
    TRACK --> WIN
    TRACK --> REC
    MAIN --> SNAP
```

---

## 2. خط أنابيب المعالجة لكل إطار

```mermaid
flowchart LR
    A["قراءة إطار"] --> B["اكتشاف الأجسام"]
    B --> C["تحليل اللون والشكل"]
    C --> D["تتبع وربط الهوية"]
    D --> E["رسم النتائج"]
    E --> F["عرض / حفظ"]
    F --> A
```

---

## 3. مسار الاكتشاف — الوضع الافتراضي (YOLO)

```mermaid
flowchart TD
    START(["إطار فيديو"]) --> LOAD["تحميل نموذج YOLOv8"]
    LOAD --> PRED["تنبؤ الأجسام في الإطار"]
    PRED --> FILTER["تصفية حسب الثقة والفئات"]
    FILTER --> BOX["استخراج صناديق الحدود"]
    BOX --> META["إضافة: مركز، مساحة، تسمية الفئة"]
    META --> OUT(["قائمة اكتشافات"])
```

---

## 4. مسار الاكتشاف — وضع الحركة فقط

```mermaid
flowchart TD
    START(["إطار فيديو"]) --> MOG2["طرح الخلفية MOG2"]
    MOG2 --> DIFF["دمج مع فرق الإطارات"]
    DIFF --> MORPH["تنظيف شكلي — Morphology"]
    MORPH --> CONT["استخراج الكونتورات"]
    CONT --> SIZE["تصفية حسب حجم المنطقة"]
    SIZE --> BOX["صناديق الحدود والأقنعة"]
    BOX --> OUT(["قائمة اكتشافات"])
```

---

## 5. تحليل خصائص كل جسم مكتشف

```mermaid
flowchart LR
    subgraph ROI["منطقة الاهتمام"]
        CROP["قص المنطقة حول الجسم"]
        MASK["قناع الجسم"]
    end

    subgraph COLOR_PATH["تحليل اللون"]
        HSV["تحويل إلى HSV"]
        RANGES["مقارنة مع نطاقات الألوان"]
        DOM["اختيار اللون السائد"]
    end

    subgraph SHAPE_PATH["تحليل الشكل"]
        APPROX["تقريب الكونتور"]
        CIRC["حساب الاستدارة"]
        CLASS["تصنيف: دائرة / مثلث / مربع / مستطيل / غير منتظم"]
        HU["حساب لحظات Hu"]
    end

    CROP --> HSV
    MASK --> HSV
    HSV --> RANGES --> DOM

    CROP --> APPROX
    APPROX --> CIRC --> CLASS
    APPROX --> HU

    DOM --> ENRICH(["جسم مُثرى بالخصائص"])
    CLASS --> ENRICH
    HU --> ENRICH
```

---

## 6. خوارزمية التتبع متعدد الأجسام

```mermaid
flowchart TD
    IN(["اكتشافات الإطار الحالي"]) --> ANALYSE["تحليل كل اكتشاف"]

    ANALYSE --> CHECK{هل توجد مسارات نشطة؟}
    CHECK -->|لا| NEW_ALL["إنشاء مسارات جديدة لكل اكتشاف"]
    CHECK -->|نعم| PREDICT["تنبؤ موقع كل مسار — Kalman"]

    PREDICT --> COST["بناء مصفوفة التكلفة — المسافة الإقليدية"]
    COST --> HUNG["الربط الأمثل — Hungarian"]
    HUNG --> MATCH{تكلفة أقل من الحد؟}

    MATCH -->|نعم| UPDATE["تحديث المسار وتصحيح Kalman"]
    MATCH -->|لا| UNMATCH_T["زيادة عداد الاختفاء للمسار"]
    MATCH -->|لا| UNMATCH_D["اكتشاف جديد → مسار جديد"]

    UPDATE --> PRUNE
    UNMATCH_T --> PRUNE
    UNMATCH_D --> PRUNE
    NEW_ALL --> OUT

    PRUNE["حذف المسارات المختفية لفترة طويلة"] --> OUT(["المسارات النشطة"])
```

---

## 7. دورة حياة مسار واحد

```mermaid
stateDiagram-v2
    [*] --> جديد: اكتشاف غير مربوط
    جديد --> نشط: إنشاء مسار + Kalman
    نشط --> نشط: مطابقة مع اكتشاف جديد
    نشط --> مؤقت_مفقود: لا مطابقة في هذا الإطار
    مؤقت_مفقود --> نشط: عودة المطابقة
    مؤقت_مفقود --> محذوف: تجاوز حد الاختفاء
    محذوف --> [*]
```

---

## 8. التصور والعرض

```mermaid
flowchart TB
    TRACKS["المسارات النشطة"] --> BOX["رسم صندوق الحدود"]
    BOX --> LABEL["بطاقة التسمية"]
    LABEL --> INFO["رقم المسار + اللون + الشكل أو اسم الفئة"]

    TRACKS --> TRAIL["مسار الحركة — اختياري"]
    TRACKS --> ARROW["سهم السرعة — اختياري"]

    FRAME["الإطار الأصلي"] --> HUD["لوحة معلومات"]
    HUD --> FPS["معدل الإطارات"]
    HUD --> COUNT["عدد المسارات"]
    HUD --> NUM["رقم الإطار"]

    BOX --> DISPLAY["نافذة Object Tracker"]
    HUD --> DISPLAY

    DEBUG{وضع التصحيح؟}
    DEBUG -->|نعم| FG["نافذة قناع الخلفية"]
    DEBUG -->|نعم| RAW["اكتشافات خام قبل التتبع"]
```

---

## 9. تفاعل المستخدم أثناء التشغيل

```mermaid
flowchart LR
    RUN(["التشغيل المستمر"]) --> KEYS{مفتاح مضغوط؟}

    KEYS -->|Q / ESC| QUIT["إنهاء"]
    KEYS -->|P| PAUSE["إيقاف / استئناف"]
    KEYS -->|R| RESET["إعادة ضبط المكتشف والمتتبع"]
    KEYS -->|D| DEBUG["تبديل وضع التصحيح"]
    KEYS -->|S| SNAP["حفظ لقطة شاشة"]

    PAUSE --> RUN
    RESET --> RUN
    DEBUG --> RUN
    SNAP --> RUN
    KEYS -->|لا شيء| RUN
```

---

## 10. هيكل الوحدات والعلاقات

```mermaid
graph TB
    MAIN["main — الحلقة الرئيسية"]
    CONFIG["config — الإعدادات"]
    DET["detector — اكتشاف الحركة"]
    YOLO["yolo_detector — اكتشاف YOLO"]
    ANAL["analyzer — تحليل اللون والشكل"]
    TRK["tracker — التتبع"]
    VIS["visualizer — الرسم والعرض"]

    MAIN --> CONFIG
    MAIN --> DET
    MAIN --> YOLO
    MAIN --> TRK
    MAIN --> VIS

    TRK --> ANAL
    TRK --> CONFIG
    DET --> CONFIG
    YOLO --> CONFIG
    ANAL --> CONFIG
    VIS --> CONFIG
    VIS --> TRK
```

---

## 11. مخطط تسلسلي — إطار واحد

```mermaid
sequenceDiagram
    participant مصدر as مصدر الفيديو
    participant رئيسي as الحلقة الرئيسية
    participant مكتشف as المكتشف
    participant محلل as المحلل
    participant متتبع as المتتبع
    participant عارض as العارض
    participant شاشة as الشاشة

    مصدر->>رئيسي: إطار جديد
    رئيسي->>مكتشف: detect
    مكتشف-->>رئيسي: قائمة اكتشافات
    رئيسي->>متتبع: update
    loop لكل اكتشاف
        متتبع->>محلل: لون + شكل + Hu
        محلل-->>متتبع: خصائص
    end
    متتبع-->>رئيسي: مسارات نشطة
    رئيسي->>عارض: رسم المسارات + HUD
    عارض-->>شاشة: إطار معرّض
```

---

## 12. خيارات التشغيل

```mermaid
flowchart TD
    START(["تشغيل البرنامج"]) --> SRC{مصدر الإدخال}
    SRC --> WEBCAM["كاميرا — رقم 0 أو 1"]
    SRC --> FILE["ملف فيديو"]

    START --> MODE{وضع الاكتشاف}
    MODE -->|افتراضي| YOLO["YOLO — أشخاص وحيوانات ومركبات"]
    MODE -->|--motion| MOT["حركة فقط — أي جسم متحرك"]

    START --> OPT{خيارات إضافية}
    OPT --> SAVE["--save حفظ الفيديو"]
    OPT --> DBG["--debug عرض التصحيح"]
    OPT --> RES["--width / --height الدقة"]

    WEBCAM --> LOOP
    FILE --> LOOP
    YOLO --> LOOP
    MOT --> LOOP
    SAVE --> LOOP
    DBG --> LOOP
    RES --> LOOP

    LOOP(["حلقة المعالجة"])
```
