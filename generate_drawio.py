"""Generate academic draw.io diagrams for the thesis."""

from pathlib import Path

# Academic styles
PROC = (
    "rounded=0;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;"
    "fontFamily=Times New Roman;fontSize=12;direction=rtl;align=center;"
)
DEC = (
    "rhombus;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;"
    "fontFamily=Times New Roman;fontSize=12;direction=rtl;align=center;"
)
TERM = (
    "ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;strokeColor=#000000;"
    "fontFamily=Times New Roman;fontSize=12;fontStyle=1;direction=rtl;align=center;"
)
IO = (
    "shape=parallelogram;perimeter=parallelogramPerimeter;whiteSpace=wrap;html=1;"
    "fixedSize=1;fillColor=#FFFFFF;strokeColor=#000000;"
    "fontFamily=Times New Roman;fontSize=12;direction=rtl;align=center;"
)
LANE = (
    "swimlane;html=1;startSize=28;fillColor=#F7F7F7;strokeColor=#000000;"
    "fontFamily=Times New Roman;fontSize=12;fontStyle=1;direction=rtl;"
)
TITLE = (
    "text;html=1;strokeColor=none;fillColor=none;align=center;verticalAlign=middle;"
    "fontFamily=Times New Roman;fontSize=14;fontStyle=1;direction=rtl;"
)
NOTE = (
    "text;html=1;strokeColor=none;fillColor=none;align=right;verticalAlign=top;"
    "fontFamily=Times New Roman;fontSize=11;fontStyle=2;direction=rtl;"
)
EDGE = (
    "edgeStyle=orthogonalEdgeStyle;rounded=0;orthogonalLoop=1;jettySize=auto;"
    "html=1;strokeColor=#000000;endArrow=classic;"
)
DASH = EDGE + "dashed=1;"

_id = 0


def nid(prefix="n"):
    global _id
    _id += 1
    return f"{prefix}{_id}"


def esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("\n", "&#10;")
    )


class Diagram:
    def __init__(self, diagram_id: str, name: str):
        self.diagram_id = diagram_id
        self.name = name
        self.cells: list[str] = []
        self.root_id = "0"
        self.layer_id = "1"

    def vertex(self, vid, value, style, x, y, w, h, parent=None):
        p = parent or self.layer_id
        self.cells.append(
            f'        <mxCell id="{vid}" value="{esc(value)}" style="{style}" '
            f'vertex="1" parent="{p}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry" />'
            f"</mxCell>"
        )

    def text(self, vid, value, style, x, y, w, h):
        self.vertex(vid, value, style, x, y, w, h)

    def swimlane(self, vid, value, x, y, w, h):
        self.vertex(vid, value, LANE, x, y, w, h)

    def edge(self, eid, src, tgt, label="", style=EDGE, points=None):
        pts = ""
        if points:
            pts = "<mxGeometry relative=\"1\" as=\"geometry\">"
            pts += "<Array as=\"points\">"
            for px, py in points:
                pts += f'<mxPoint x="{px}" y="{py}"/>'
            pts += "</Array></mxGeometry>"
        else:
            pts = '<mxGeometry relative="1" as="geometry" />'
        lbl = f' value="{esc(label)}"' if label else ""
        self.cells.append(
            f'        <mxCell id="{eid}"{lbl} style="{style}" edge="1" '
            f'parent="{self.layer_id}" source="{src}" target="{tgt}">'
            f"{pts}</mxCell>"
        )

    def render(self) -> str:
        body = "\n".join(self.cells)
        return f"""  <diagram id="{self.diagram_id}" name="{esc(self.name)}">
    <mxGraphModel dx="1200" dy="900" grid="1" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" pageWidth="827" pageHeight="1169" math="0" shadow="0">
      <root>
        <mxCell id="{self.root_id}" />
        <mxCell id="{self.layer_id}" parent="{self.root_id}" />
{body}
      </root>
    </mxGraphModel>
  </diagram>"""


def page_architecture() -> Diagram:
    d = Diagram("fig01", "الشكل (1) — المخطط المعماري للنظام")
    d.text("t1", "المخطط المعماري لمكوّنات نظام اكتشاف وتتبع الأجسام المتحركة", TITLE, 80, 20, 660, 30)

    lanes = [
        ("طبقة الإدخال", "كاميرا ويب / ملف فيديو", 80, 70, 660, 70),
        ("طبقة الاقتناء", "قراءة الإطارات وتجهيز مصدر الفيديو (OpenCV)", 80, 160, 660, 70),
        ("طبقة الاكتشاف", "YOLOv8 (افتراضي)  |  طرح الخلفية MOG2 (اختياري)", 80, 250, 660, 70),
        ("طبقة التتبع", "مرشح كالمان + الخوارزمية المجرية + تحليل اللون والشكل", 80, 340, 660, 80),
        ("طبقة العرض", "رسم الحدود، التسميات، ومؤشرات الأداء (HUD)", 80, 440, 660, 70),
        ("طبقة الإخراج", "عرض حي  |  تسجيل فيديو  |  لقطات شاشة", 80, 530, 660, 70),
    ]
    ids = []
    for i, (title, body, x, y, w, h) in enumerate(lanes):
        lid = nid("l")
        ids.append(lid)
        d.swimlane(lid, title, x, y, w, h)
        cid = nid("c")
        d.vertex(cid, body, PROC, 20, 35, w - 40, 30, parent=lid)

    for a, b in zip(ids, ids[1:]):
        d.edge(nid("e"), a, b)

    d.vertex("cfg", "ملف الإعدادات المركزي (config)", PROC, 80, 630, 660, 45)
    for lid in ids:
        d.edge(nid("e"), "cfg", lid, style=DASH)

    d.text(
        "n1",
        "ملاحظة: يُنفَّذ النظام في حلقة زمنية مستمرة؛ كل إطار يمرّ عبر الطبقات أعلاه.",
        NOTE,
        80,
        700,
        660,
        40,
    )
    return d


def page_pipeline() -> Diagram:
    d = Diagram("fig02", "الشكل (2) — خط أنابيب المعالجة")
    d.text("t1", "خط أنابيب معالجة الإطار الواحد", TITLE, 120, 30, 580, 30)

    steps = [
        ("بداية الإطار", TERM, 310, 80, 200, 45),
        ("قراءة الإطار", PROC, 310, 160, 200, 45),
        ("اكتشاف الأجسام", PROC, 310, 240, 200, 45),
        ("تحليل الخصائص\n(لون — شكل)", PROC, 310, 320, 200, 55),
        ("تتبع وربط الهوية", PROC, 310, 405, 200, 45),
        ("تصور النتائج", PROC, 310, 485, 200, 45),
        ("عرض / حفظ", IO, 310, 565, 200, 45),
        ("الإطار التالي", TERM, 310, 650, 200, 45),
    ]
    ids = []
    for val, style, x, y, w, h in steps:
        vid = nid("s")
        ids.append(vid)
        d.vertex(vid, val, style, x, y, w, h)

    for a, b in zip(ids, ids[1:]):
        d.edge(nid("e"), a, b)

    d.edge(nid("e"), ids[-1], ids[1], "تكرار", points=[(120, 672), (120, 182)])
    return d


def page_main_flow() -> Diagram:
    d = Diagram("fig02", "الشكل (2) — مخطط تدفق الخوارزمية الرئيسية")
    d.text("t1", "مخطط تدفق الخوارزمية الرئيسية للنظام", TITLE, 100, 20, 620, 30)

    nodes = [
        ("n_start", "البداية", TERM, 330, 60, 160, 45),
        ("n_init", "تهيئة النظام وقراءة المدخلات", PROC, 300, 130, 220, 45),
        ("n_open", "فتح مصدر الفيديو", PROC, 300, 200, 220, 45),
        ("n_read", "قراءة إطار جديد", PROC, 300, 270, 220, 45),
        ("n_ok", "هل نجحت القراءة؟", DEC, 320, 340, 180, 70),
        ("n_fail", "معالجة الفشل\nأو إعادة التشغيل", PROC, 600, 345, 170, 55),
        ("n_det", "اكتشاف الأجسام", PROC, 300, 440, 220, 45),
        ("n_trk", "تحديث التتبع وربط الهوية", PROC, 300, 510, 220, 45),
        ("n_vis", "رسم النتائج وعرضها", PROC, 300, 580, 220, 45),
        ("n_key", "طلب إنهاء؟", DEC, 330, 650, 160, 70),
        ("n_end", "النهاية", TERM, 330, 760, 160, 45),
    ]
    for vid, val, style, x, y, w, h in nodes:
        d.vertex(vid, val, style, x, y, w, h)

    d.edge("e1", "n_start", "n_init")
    d.edge("e2", "n_init", "n_open")
    d.edge("e3", "n_open", "n_read")
    d.edge("e4", "n_read", "n_ok")
    d.edge("e5", "n_ok", "n_det", "نعم")
    d.edge("e6", "n_ok", "n_fail", "لا")
    d.edge("e7", "n_fail", "n_read", "إعادة المحاولة", points=[(760, 372), (760, 292)])
    d.edge("e8", "n_det", "n_trk")
    d.edge("e9", "n_trk", "n_vis")
    d.edge("e10", "n_vis", "n_key")
    d.edge("e11", "n_key", "n_end", "نعم")
    d.edge("e12", "n_key", "n_read", "لا", points=[(120, 685), (120, 292)])
    return d


def page_detection() -> Diagram:
    """YOLO + Motion in one diagram — two alternate paths."""
    d = Diagram("fig03", "الشكل (3) — آلية اكتشاف الأجسام")
    d.text(
        "t1",
        "مخطط تدفق آلية اكتشاف الأجسام (مساران بديلان)",
        TITLE,
        80,
        20,
        660,
        30,
    )

    d.vertex("d0", "إدخال الإطار", TERM, 300, 70, 220, 45)
    d.vertex("d1", "اختيار وضع الاكتشاف", DEC, 310, 150, 200, 70)

    # YOLO path (left)
    d.swimlane("d_yolo", "المسار الافتراضي — YOLOv8", 40, 260, 350, 280)
    d.vertex("dy1", "تحميل النموذج وتنبؤ الأجسام", PROC, 20, 40, 310, 40, parent="d_yolo")
    d.vertex("dy2", "تصفية حسب الثقة والفئات", PROC, 20, 95, 310, 40, parent="d_yolo")
    d.vertex("dy3", "استخراج صناديق الحدود والتصنيف", PROC, 20, 150, 310, 45, parent="d_yolo")

    # Motion path (right)
    d.swimlane("d_mot", "المسار الاختياري — طرح الخلفية", 430, 260, 350, 280)
    d.vertex("dm1", "طرح الخلفية MOG2 + فرق الإطارات", PROC, 20, 40, 310, 45, parent="d_mot")
    d.vertex("dm2", "تنظيف شكلي واستخراج الكونتورات", PROC, 20, 100, 310, 45, parent="d_mot")
    d.vertex("dm3", "تصفية حسب المساحة واستخراج الحدود", PROC, 20, 160, 310, 45, parent="d_mot")

    d.vertex("d2", "قائمة الاكتشافات الموحّدة", TERM, 280, 580, 260, 45)

    d.edge("de1", "d0", "d1")
    d.edge("de2", "d1", "d_yolo", "YOLO")
    d.edge("de3", "d1", "d_mot", "حركة")
    d.edge("de4", "dy1", "dy2")
    d.edge("de5", "dy2", "dy3")
    d.edge("de6", "dm1", "dm2")
    d.edge("de7", "dm2", "dm3")
    d.edge("de8", "dy3", "d2")
    d.edge("de9", "dm3", "d2")
    return d


def page_yolo() -> Diagram:
    d = Diagram("fig04", "الشكل (4) — وحدة الاكتشاف (YOLOv8)")
    d.text("t1", "مخطط تدفق وحدة الاكتشاف المعتمدة على YOLOv8", TITLE, 80, 20, 660, 30)

    flow = [
        ("y0", "إدخال الإطار", TERM, 300, 70, 220, 45),
        ("y1", "تحميل نموذج YOLOv8", PROC, 300, 140, 220, 45),
        ("y2", "تنبؤ الأجسام في الإطار", PROC, 300, 210, 220, 45),
        ("y3", "تصفية حسب عتبة الثقة ونسبة التداخل", PROC, 300, 280, 220, 55),
        ("y4", "استخراج صناديق الحدود", PROC, 300, 360, 220, 45),
        ("y5", "هل توجد صناديق صالحة؟", DEC, 310, 430, 200, 70),
        ("y6", "حساب المركز والمساحة وتسمية الفئة", PROC, 300, 540, 220, 55),
        ("y7", "إضافة إلى قائمة الاكتشافات", PROC, 300, 620, 220, 45),
        ("y8", "إخراج قائمة الاكتشافات", TERM, 300, 700, 220, 45),
    ]
    for item in flow:
        d.vertex(*item)

    d.edge("ye1", "y0", "y1")
    d.edge("ye2", "y1", "y2")
    d.edge("ye3", "y2", "y3")
    d.edge("ye4", "y3", "y4")
    d.edge("ye5", "y4", "y5")
    d.edge("ye6", "y5", "y6", "نعم")
    d.edge("ye7", "y6", "y7")
    d.edge("ye8", "y7", "y5", "المزيد", points=[(120, 642), (120, 465)])
    d.edge("ye9", "y5", "y8", "لا")
    return d


def page_motion() -> Diagram:
    d = Diagram("fig05", "الشكل (5) — وحدة الاكتشاف (الحركة)")
    d.text("t1", "مخطط تدفق وحدة الاكتشاف المعتمدة على الحركة (MOG2)", TITLE, 60, 20, 700, 30)

    flow = [
        ("m0", "إدخال الإطار", TERM, 300, 70, 220, 45),
        ("m1", "طرح الخلفية MOG2", PROC, 300, 140, 220, 45),
        ("m2", "إزالة الظلال ودمج فرق الإطارات", PROC, 300, 210, 220, 55),
        ("m3", "عمليات مورفولوجية للتنظيف", PROC, 300, 290, 220, 45),
        ("m4", "استخراج الكونتورات", PROC, 300, 360, 220, 45),
        ("m5", "تصفية حسب مساحة المنطقة", PROC, 300, 430, 220, 45),
        ("m6", "استخراج صناديق الحدود والأقنعة", PROC, 300, 500, 220, 55),
        ("m7", "إخراج قائمة الاكتشافات", TERM, 300, 580, 220, 45),
    ]
    for item in flow:
        d.vertex(*item)
    ids = [f"m{i}" for i in range(8)]
    for a, b in zip(ids, ids[1:]):
        d.edge(nid("e"), a, b)
    return d


def page_analyzer() -> Diagram:
    d = Diagram("fig06", "الشكل (6) — وحدة تحليل الخصائص")
    d.text("t1", "مخطط تدفق وحدة تحليل خصائص الجسم المكتشف", TITLE, 80, 20, 660, 30)

    d.vertex("a0", "إدخال منطقة الاهتمام (ROI)", TERM, 280, 70, 260, 45)
    d.swimlane("a_lane1", "تحليل اللون", 60, 150, 320, 220)
    d.vertex("a1", "تحويل إلى فضاء HSV", PROC, 20, 40, 280, 40, parent="a_lane1")
    d.vertex("a2", "مقارنة مع نطاقات الألوان المعرّفة", PROC, 20, 95, 280, 45, parent="a_lane1")
    d.vertex("a3", "تحديد اللون السائد", PROC, 20, 155, 280, 40, parent="a_lane1")

    d.swimlane("a_lane2", "تحليل الشكل", 440, 150, 320, 280)
    d.vertex("b1", "تقريب الكونتور (approxPolyDP)", PROC, 20, 40, 280, 40, parent="a_lane2")
    d.vertex("b2", "حساب الاستدارة ونسبة الأبعاد", PROC, 20, 95, 280, 45, parent="a_lane2")
    d.vertex("b3", "تصنيف الشكل الهندسي", PROC, 20, 155, 280, 40, parent="a_lane2")
    d.vertex("b4", "استخراج لحظات Hu", PROC, 20, 210, 280, 40, parent="a_lane2")

    d.vertex("a4", "دمج الخصائص المستخرجة", PROC, 280, 470, 260, 45)
    d.vertex("a5", "إخراج الجسم المُثرى", TERM, 280, 550, 260, 45)

    d.edge("ae1", "a0", "a_lane1")
    d.edge("ae2", "a0", "a_lane2")
    d.edge("ae3", "a1", "a2")
    d.edge("ae4", "a2", "a3")
    d.edge("ae5", "b1", "b2")
    d.edge("ae6", "b2", "b3")
    d.edge("ae7", "b3", "b4")
    d.edge("ae8", "a3", "a4")
    d.edge("ae9", "b4", "a4")
    d.edge("ae10", "a4", "a5")
    return d


def page_tracker() -> Diagram:
    d = Diagram("fig04", "الشكل (4) — خوارزمية التتبع")
    d.text("t1", "مخطط تدفق خوارزمية التتبع متعدد الأجسام", TITLE, 90, 20, 640, 30)

    nodes = [
        ("t0", "إدخال اكتشافات الإطار", TERM, 300, 60, 220, 45),
        ("t1", "تحليل خصائص كل اكتشاف", PROC, 300, 130, 220, 45),
        ("t2", "هل توجد مسارات نشطة؟", DEC, 310, 200, 200, 70),
        ("t3", "إنشاء مسارات جديدة", PROC, 80, 300, 180, 45),
        ("t4", "تنبؤ المواقع (Kalman)", PROC, 300, 300, 220, 45),
        ("t5", "بناء مصفوفة التكلفة", PROC, 300, 370, 220, 45),
        ("t6", "الربط الأمثل (Hungarian)", PROC, 300, 440, 220, 45),
        ("t7", "تحديث المسارات المطابقة", PROC, 300, 510, 220, 45),
        ("t8", "معالجة غير المطابقات", PROC, 300, 580, 220, 45),
        ("t9", "حذف المسارات المنتهية", PROC, 300, 650, 220, 45),
        ("t10", "إخراج المسارات النشطة", TERM, 300, 720, 220, 45),
    ]
    for n in nodes:
        d.vertex(*n)

    d.edge("te1", "t0", "t1")
    d.edge("te2", "t1", "t2")
    d.edge("te3", "t2", "t3", "لا")
    d.edge("te4", "t2", "t4", "نعم")
    d.edge("te5", "t3", "t10")
    d.edge("te6", "t4", "t5")
    d.edge("te7", "t5", "t6")
    d.edge("te8", "t6", "t7")
    d.edge("te9", "t7", "t8")
    d.edge("te10", "t8", "t9")
    d.edge("te11", "t9", "t10")
    return d


def page_lifecycle() -> Diagram:
    d = Diagram("fig08", "الشكل (8) — دورة حياة المسار")
    d.text("t1", "مخطط حالات دورة حياة مسار التتبع", TITLE, 150, 20, 520, 30)

    states = [
        ("s_new", "جديد", 330, 90, 160, 50),
        ("s_act", "نشط", 330, 200, 160, 50),
        ("s_lost", "مؤقت مفقود", 330, 310, 160, 50),
        ("s_del", "محذوف", 330, 420, 160, 50),
    ]
    for vid, val, x, y, w, h in states:
        d.vertex(vid, val, TERM, x, y, w, h)

    d.edge("se1", "s_new", "s_act", "إنشاء مسار")
    d.edge("se2", "s_act", "s_act", "مطابقة مستمرة", points=[(520, 225), (520, 250), (410, 250), (410, 225)])
    d.edge("se3", "s_act", "s_lost", "لا مطابقة")
    d.edge("se4", "s_lost", "s_act", "عودة المطابقة")
    d.edge("se5", "s_lost", "s_del", "تجاوز حد الاختفاء")

    d.text(
        "sn",
        "يُعاد رقم المسار (ID) عند الإنشاء ويُحافظ عليه طوال فترة النشاط.",
        NOTE,
        100,
        500,
        620,
        40,
    )
    return d


def page_visualizer() -> Diagram:
    d = Diagram("fig09", "الشكل (9) — وحدة العرض والتصور")
    d.text("t1", "مخطط تدفق وحدة العرض والتصور البصري", TITLE, 100, 20, 620, 30)

    d.vertex("v0", "إدخال المسارات والإطار", TERM, 300, 70, 220, 45)
    d.vertex("v1", "رسم صناديق الحدود", PROC, 300, 140, 220, 45)
    d.vertex("v2", "إضافة بطاقة التسمية\n(المعرّف — اللون — الشكل / الفئة)", PROC, 300, 210, 220, 55)
    d.vertex("v3", "رسم مسار الحركة (اختياري)", PROC, 80, 300, 200, 45)
    d.vertex("v4", "رسم سهم السرعة (اختياري)", PROC, 310, 300, 200, 45)
    d.vertex("v5", "إضافة لوحة المعلومات (FPS — العدد — الإطار)", PROC, 540, 300, 200, 55)
    d.vertex("v6", "وضع التصحيح مفعّل؟", DEC, 310, 390, 200, 70)
    d.vertex("v7", "عرض الاكتشافات الخام وقناع الخلفية", PROC, 80, 490, 240, 55)
    d.vertex("v8", "عرض النافذة الرئيسية", PROC, 300, 580, 220, 45)
    d.vertex("v9", "إخراج الإطار المُعرَّض", TERM, 300, 660, 220, 45)

    d.edge("ve1", "v0", "v1")
    d.edge("ve2", "v1", "v2")
    d.edge("ve3", "v2", "v3")
    d.edge("ve4", "v2", "v4")
    d.edge("ve5", "v2", "v5")
    d.edge("ve6", "v3", "v6")
    d.edge("ve7", "v4", "v6")
    d.edge("ve8", "v5", "v6")
    d.edge("ve9", "v6", "v7", "نعم")
    d.edge("ve10", "v6", "v8", "لا")
    d.edge("ve11", "v7", "v8")
    d.edge("ve12", "v8", "v9")
    return d


def page_modules() -> Diagram:
    d = Diagram("fig10", "الشكل (10) — الهيكل البرمجي")
    d.text("t1", "مخطط الهيكل البرمجي وعلاقات الوحدات", TITLE, 120, 20, 580, 30)

    d.swimlane("mod_main", "الحلقة الرئيسية (main)", 250, 70, 320, 90)
    d.vertex("mm", "إدارة الفيديو والتحكم", PROC, 20, 40, 280, 40, parent="mod_main")

    d.swimlane("mod_cfg", "الإعدادات (config)", 60, 200, 200, 80)
    d.vertex("mc", "المعاملات المركزية", PROC, 20, 35, 160, 35, parent="mod_cfg")

    d.swimlane("mod_det", "الاكتشاف", 60, 320, 200, 110)
    d.vertex("md1", "detector — حركة", PROC, 20, 40, 160, 30, parent="mod_det")
    d.vertex("md2", "yolo_detector", PROC, 20, 75, 160, 30, parent="mod_det")

    d.swimlane("mod_trk", "التتبع (tracker)", 290, 320, 240, 110)
    d.vertex("mt", "Kalman + Hungarian", PROC, 20, 40, 200, 35, parent="mod_trk")

    d.swimlane("mod_an", "التحليل (analyzer)", 560, 320, 210, 110)
    d.vertex("ma", "لون — شكل — Hu", PROC, 20, 40, 170, 35, parent="mod_an")

    d.swimlane("mod_vis", "العرض (visualizer)", 290, 470, 240, 90)
    d.vertex("mv", "رسم — HUD — تصحيح", PROC, 20, 40, 200, 35, parent="mod_vis")

    for src, tgt in [
        ("mod_main", "mod_det"),
        ("mod_main", "mod_trk"),
        ("mod_main", "mod_vis"),
        ("mod_trk", "mod_an"),
        ("mod_cfg", "mod_main"),
        ("mod_cfg", "mod_det"),
        ("mod_cfg", "mod_trk"),
        ("mod_cfg", "mod_an"),
        ("mod_cfg", "mod_vis"),
        ("mod_trk", "mod_vis"),
    ]:
        d.edge(nid("e"), src, tgt)

    return d


def main():
    global _id
    _id = 0
    # Four essential thesis diagrams only
    pages = [
        page_architecture(),   # الشكل (1)
        page_main_flow(),      # الشكل (2)
        page_detection(),      # الشكل (3)
        page_tracker(),        # الشكل (4)
    ]
    parts = [
        '<mxfile host="app.diagrams.net" modified="2026-06-16" '
        'agent="generate_drawio.py" version="24.0.0" type="device">'
    ]
    parts.extend(p.render() for p in pages)
    parts.append("</mxfile>")
    for name in ("thesis-diagrams.drawio", "flowcharts.drawio"):
        out = Path(__file__).with_name(name)
        out.write_text("\n".join(parts), encoding="utf-8")
        print(f"Wrote {out} ({len(pages)} pages)")


if __name__ == "__main__":
    main()
