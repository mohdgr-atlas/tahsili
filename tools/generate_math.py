# -*- coding: utf-8 -*-
"""
مولّد بنك أسئلة الرياضيات (رياضيات 1 و 2 و 3) — أسئلة أصلية بصياغة جديدة.
التشغيل:  python3 tools/generate_math.py
الناتج:   questions/math1.txt ... questions/math3.txt
تنبيه: يعيد توليد الملفات من الصفر ويحذف أي إضافات يدوية عليها.
"""
import random, math, os, re

random.seed(2026)
LET = 'أبجد'
G = 9.8

# ---------------------------------------------------------------- أدوات عامة
def f(x, nd=2):
    """تنسيق رقم: بلا أصفار زائدة، وإشارة سالب رياضية."""
    if abs(x) < 1e-12: x = 0.0
    if abs(x - round(x)) < 1e-9:
        s = str(int(round(x)))
    else:
        s = f"{x:.{nd}f}"
        if '.' in s: s = s.rstrip('0').rstrip('.')
    return s.replace('-', '−')

def perturb(s, i):
    return re.sub(r'\d+(\.\d+)?', lambda m: f(float(m.group()) + i), s, count=1)

class Bank:
    def __init__(self):
        self.lessons = {}   # name -> list of lines
        self.seen = set()
    def add(self, lesson, text, correct, wrong, expl, svg=None):
        key = text + (svg or '')
        if key in self.seen: return False
        opts = [correct]
        for w in wrong:
            if w not in opts: opts.append(w)
        i = 1
        while len(opts) < 4:
            if i > 40: return False
            w = perturb(correct, i if i % 2 else -i); i += 1
            if w not in opts: opts.append(w)
        fixm = lambda o: re.sub(r'(^|\s)-(?=\d)', r'\1−', o)
        opts = [fixm(o) for o in opts[:4]]; correct = fixm(correct)
        if len(set(opts)) < 4: return False
        random.shuffle(opts)
        for s in [text, expl] + opts:
            assert '|' not in s, s
        line = f"q|{text}|{'|'.join(opts)}|{LET[opts.index(correct)]}|{expl}"
        if svg: line += '|svg:' + svg
        self.lessons.setdefault(lesson, []).append(line)
        self.seen.add(key)
        return True
    def count(self, lesson): return len(self.lessons.get(lesson, []))
    def write(self, path, order):
        with open(path, 'w', encoding='utf-8') as fh:
            for l in order:
                fh.write(f'L|{l}\n')
                for line in self.lessons[l]: fh.write(line + '\n')

def fill(bank, lesson, target, templates):
    """يكرر القوالب العددية بقيم جديدة حتى يصل الدرس للعدد المطلوب."""
    k = 0; tries = 0
    while bank.count(lesson) < target and tries < 5000:
        templates[k % len(templates)](lesson); k += 1; tries += 1
    assert bank.count(lesson) >= target, (lesson, bank.count(lesson))
    bank.lessons[lesson] = bank.lessons[lesson][:target]

def concept(bank, lesson, items):
    for text, correct, wrong, expl in items:
        bank.add(lesson, text, correct, wrong, expl)

# ---------------------------------------------------------------- رسوم SVG
FONT = "font-family='Tahoma,Arial,sans-serif'"
def svg_wrap(w, h, body):
    return (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {w} {h}' width='100%' "
            f"style='max-width:{w}px;direction:ltr' direction='ltr' {FONT} font-size='13'>"
            "<defs><marker id='ah' viewBox='0 0 10 10' refX='9' refY='5' markerWidth='7' markerHeight='7' orient='auto-start-reverse'>"
            "<path d='M0,0L10,5L0,10z' fill='#333'/></marker></defs>" + body + "</svg>")

def svg_graph(points, xl, yl, xmax, ymin, ymax, xstep, ystep):
    W, H, L, B, T, R = 340, 220, 44, 30, 14, 16
    pw, ph = W - L - R, H - B - T
    X = lambda x: L + pw * x / xmax
    Y = lambda y: T + ph * (ymax - y) / (ymax - ymin)
    b = []
    x = 0
    while x <= xmax + 1e-9:
        b.append(f"<line x1='{X(x):.1f}' y1='{T}' x2='{X(x):.1f}' y2='{T+ph}' stroke='#e3e6ee'/>")
        b.append(f"<text x='{X(x):.1f}' y='{T+ph+16}' text-anchor='middle' fill='#555' font-size='11'>{f(x)}</text>")
        x += xstep
    y = ymin
    while y <= ymax + 1e-9:
        b.append(f"<line x1='{L}' y1='{Y(y):.1f}' x2='{L+pw}' y2='{Y(y):.1f}' stroke='#e3e6ee'/>")
        b.append(f"<text x='{L-6}' y='{Y(y)+4:.1f}' text-anchor='end' fill='#555' font-size='11'>{f(y)}</text>")
        y += ystep
    b.append(f"<line x1='{L}' y1='{Y(0):.1f}' x2='{L+pw+6}' y2='{Y(0):.1f}' stroke='#333' marker-end='url(#ah)'/>")
    b.append(f"<line x1='{L}' y1='{T+ph}' x2='{L}' y2='{T-6}' stroke='#333' marker-end='url(#ah)'/>")
    b.append(f"<text x='{L+pw}' y='{Y(0)-6:.1f}' text-anchor='end' font-size='12'>{xl}</text>")
    b.append(f"<text x='{L+10}' y='{T+6}' font-size='12' fill='#333'>{yl}</text>")
    pts = ' '.join(f"{X(px):.1f},{Y(py):.1f}" for px, py in points)
    b.append(f"<polyline points='{pts}' fill='none' stroke='#5b4bdb' stroke-width='3'/>")
    return svg_wrap(W, H, ''.join(b))



# ---------------------------------------------------------------- أدوات رياضية
from fractions import Fraction as Fr
SUP = str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹')
def E(s):
    """يعزل التعبير الرياضي ليظهر من اليسار إلى اليمين داخل النص العربي."""
    return '⁦' + s + '⁩'
def n(x):
    """رقم بإشارة سالب رياضية."""
    if isinstance(x, Fr):
        s = str(x.numerator) if x.denominator == 1 else f'{x.numerator}/{x.denominator}'
        return s.replace('-', '−')
    return f(x)
def sg(x):
    """حد بإشارته داخل تعبير: + 3 أو − 3"""
    return f'+ {n(x)}' if x >= 0 else f'− {n(-x)}'
def poly(cs, var='x'):
    """cs من الأعلى درجة: [a, b, c] → ax² + bx + c"""
    deg = len(cs) - 1; out = []
    for i, c in enumerate(cs):
        p = deg - i
        if c == 0: continue
        mag = abs(c); coef = '' if (mag == 1 and p > 0) else n(mag)
        if isinstance(mag, Fr) and mag.denominator != 1 and p > 0: coef = f'({n(mag)})'
        term = coef + (var if p >= 1 else '') + (str(p).translate(SUP) if p > 1 else '')
        if not out: out.append(('−' if c < 0 else '') + term)
        else: out.append(('− ' if c < 0 else '+ ') + term)
    return ' '.join(out) if out else '0'
def peval(cs, x):
    r = 0
    for c in cs: r = r * x + c
    return r
def sqrt_s(k):
    """تبسيط الجذر: √k → a√b"""
    a, b = 1, k
    for i in range(int(math.isqrt(k)), 1, -1):
        if k % (i * i) == 0: a, b = i, k // (i * i); break
    if b == 1: return str(a)
    return (str(a) if a > 1 else '') + f'√{b}'
def other(vals, right, k=3):
    return [v for v in vals if v != right][:k]

def svg_triangle(labels, vlabels=('A', 'B', 'C')):
    W, H = 320, 190; A, B, C = (40, 165), (280, 165), (190, 30)
    b = [f"<polygon points='{A[0]},{A[1]} {B[0]},{B[1]} {C[0]},{C[1]}' fill='#eef0ff' stroke='#5b4bdb' stroke-width='2'/>"]
    for (x, y), t, (dx, dy) in zip([A, B, C], vlabels, [(-16, 14), (8, 14), (0, -8)]):
        b.append(f"<text x='{x+dx}' y='{y+dy}' font-weight='bold'>{t}</text>")
    for (x, y), t, (dx, dy) in zip([A, B, C], labels, [(34, -8), (-44, -8), (-14, 34)]):
        if t: b.append(f"<text x='{x+dx}' y='{y+dy}' fill='#d33' font-size='13'>{t}</text>")
    return svg_wrap(W, H, ''.join(b))

def svg_circle_angle(center_lab, arc_lab, inscribed=False, arc=100):
    W, H = 260, 230; cx, cy, r = 130, 105, 85
    a1, a2 = math.radians(270 - arc / 2), math.radians(270 + arc / 2)
    p1 = (cx + r * math.cos(a1), cy - r * math.sin(a1)); p2 = (cx + r * math.cos(a2), cy - r * math.sin(a2))
    large = 1 if arc > 180 else 0
    b = [f"<circle cx='{cx}' cy='{cy}' r='{r}' fill='none' stroke='#5b4bdb' stroke-width='2'/>",
         f"<path d='M{p1[0]:.1f},{p1[1]:.1f} A{r},{r} 0 {large},0 {p2[0]:.1f},{p2[1]:.1f}' fill='none' stroke='#d33' stroke-width='4'/>",
         f"<text x='{cx}' y='{cy+r+20}' text-anchor='middle' fill='#d33'>{arc_lab}</text>"]
    v = (cx, cy) if not inscribed else (cx, cy - r)
    b.append(f"<line x1='{v[0]}' y1='{v[1]}' x2='{p1[0]:.1f}' y2='{p1[1]:.1f}' stroke='#333' stroke-width='2'/>")
    b.append(f"<line x1='{v[0]}' y1='{v[1]}' x2='{p2[0]:.1f}' y2='{p2[1]:.1f}' stroke='#333' stroke-width='2'/>")
    b.append(f"<circle cx='{v[0]}' cy='{v[1]}' r='3' fill='#333'/>")
    if center_lab: b.append(f"<text x='{v[0]}' y='{v[1]-8}' text-anchor='middle' font-weight='bold'>{center_lab}</text>")
    return svg_wrap(W, H, ''.join(b))

def svg_plot(fn, xmin, xmax, ymin, ymax, label='f(x)'):
    W, H = 320, 240; L, R, T, B = 20, 20, 15, 20
    pw, ph = W - L - R, H - T - B
    X = lambda x: L + pw * (x - xmin) / (xmax - xmin)
    Y = lambda y: T + ph * (ymax - y) / (ymax - ymin)
    b = []
    for x in range(math.ceil(xmin), math.floor(xmax) + 1):
        b.append(f"<line x1='{X(x):.1f}' y1='{T}' x2='{X(x):.1f}' y2='{T+ph}' stroke='#eceef4'/>")
        if x != 0: b.append(f"<text x='{X(x):.1f}' y='{Y(0)+14:.1f}' text-anchor='middle' font-size='10' fill='#666'>{n(x)}</text>")
    for y in range(math.ceil(ymin), math.floor(ymax) + 1):
        b.append(f"<line x1='{L}' y1='{Y(y):.1f}' x2='{L+pw}' y2='{Y(y):.1f}' stroke='#eceef4'/>")
        if y != 0: b.append(f"<text x='{X(0)-5:.1f}' y='{Y(y)+4:.1f}' text-anchor='end' font-size='10' fill='#666'>{n(y)}</text>")
    b.append(f"<line x1='{L}' y1='{Y(0):.1f}' x2='{L+pw}' y2='{Y(0):.1f}' stroke='#333' marker-end='url(#ah)'/>")
    b.append(f"<line x1='{X(0):.1f}' y1='{T+ph}' x2='{X(0):.1f}' y2='{T}' stroke='#333' marker-end='url(#ah)'/>")
    pts = []; seg = []
    steps = 240
    for i in range(steps + 1):
        x = xmin + (xmax - xmin) * i / steps
        try: y = fn(x)
        except Exception: y = None
        if y is None or y < ymin - 1 or y > ymax + 1:
            if len(seg) > 1: pts.append(seg)
            seg = []; continue
        seg.append(f"{X(x):.1f},{Y(y):.1f}")
    if len(seg) > 1: pts.append(seg)
    for s in pts: b.append(f"<polyline points='{' '.join(s)}' fill='none' stroke='#5b4bdb' stroke-width='3'/>")
    b.append(f"<text x='{L+pw-4}' y='{T+12}' text-anchor='end' fill='#5b4bdb' font-size='12'>{label}</text>")
    return svg_wrap(W, H, ''.join(b))

# ================================================================= رياضيات 1
M1 = ['التبرير والبرهان', 'المسلمات والعلاقات بين الزوايا', 'المستقيم والميل', 'المثلث', 'المضلعات والأشكال الرباعية', 'التشابه', 'التحويلات الهندسية', 'الدائرة']
M1T = [30, 25, 40, 40, 35, 30, 25, 25]
b1 = Bank()

L = M1[0]
concept(b1, L, [
 ('العبارة «إذا كان p فإن q» تسمى عبارة:', 'شرطية', ['ثنائية الشرط', 'نفي', 'وصل'], 'p الفرض و q النتيجة.'),
 ('عكس العبارة الشرطية «إذا كان p فإن q» هو:', 'إذا كان q فإن p', ['إذا لم يكن p فإن ليس q', 'إذا لم يكن q فإن ليس p', 'p و q'], 'نبدّل الفرض والنتيجة.'),
 ('معاكس الإيجاب للعبارة «إذا كان p فإن q» هو:', 'إذا لم يكن q فإن ليس p', ['إذا كان q فإن p', 'إذا لم يكن p فإن ليس q', 'p أو q'], 'نبدّل وننفي معاً، وله قيمة الصواب نفسها للعبارة الأصلية.'),
 ('المعكوس للعبارة «إذا كان p فإن q» هو:', 'إذا لم يكن p فإن ليس q', ['إذا كان q فإن p', 'إذا لم يكن q فإن ليس p', 'p وليس q'], 'ننفي الفرض والنتيجة.'),
 ('العبارة التي لها دائماً قيمة الصواب نفسها للعبارة الشرطية هي:', 'معاكس الإيجاب', ['العكس', 'المعكوس', 'النفي'], 'متكافئتان منطقياً.'),
 ('المثال الذي يُثبت خطأ تخمين يسمى:', 'مثالاً مضاداً', ['برهاناً', 'مسلمة', 'نظرية'], 'مثال واحد يكفي لنفي التخمين.'),
 ('التبرير الذي يستعمل أمثلة محددة للوصول إلى تخمين يسمى:', 'التبرير الاستقرائي', ['التبرير الاستنتاجي', 'البرهان الحر', 'البرهان الجبري'], 'الاستنتاجي يستعمل الحقائق والقوانين.'),
 ('العبارة التي تُقبل صحتها دون برهان تسمى:', 'مسلمة', ['نظرية', 'نتيجة', 'تخمين'], 'النظرية تحتاج إلى برهان.'),
 ('يكون الوصل (p ∧ q) صائباً فقط عندما:', 'تكون p و q صائبتين معاً', ['تكون إحداهما صائبة', 'تكونان خاطئتين', 'تكون p خاطئة'], 'جدول الصواب للوصل.'),
 ('يكون الفصل (p ∨ q) خاطئاً فقط عندما:', 'تكون p و q خاطئتين معاً', ['تكونان صائبتين', 'تكون إحداهما صائبة', 'تكون q صائبة'], 'جدول الصواب للفصل.'),
 ('العبارة الشرطية تكون خاطئة فقط عندما:', 'يكون الفرض صائباً والنتيجة خاطئة', ['يكون الفرض خاطئاً', 'تكون النتيجة صائبة', 'يكونان خاطئين'], 'جدول الصواب للشرطية.'),
])
def t_truth(L):
    p = random.choice([True, False]); q = random.choice([True, False]); op = random.choice(['∧', '∨', '→'])
    v = {'∧': p and q, '∨': p or q, '→': (not p) or q}[op]
    tv = lambda x: 'صائبة' if x else 'خاطئة'
    b1.add(L, f'إذا كانت p {tv(p)} و q {tv(q)} ، فإن العبارة {E("p " + op + " q")} تكون:', tv(v), [tv(not v), 'غير محددة', 'صائبة وخاطئة معاً'], 'نطبق جدول الصواب.')
def t_pattern(L):
    k = random.choice(['ar', 'geo', 'sq'])
    if k == 'ar':
        a, d = random.randint(-5, 10), random.choice([3, 4, 5, 7, -2, -3]); s = [a + d * i for i in range(4)]; nx = a + 4 * d
    elif k == 'geo':
        a, r = random.choice([1, 2, 3, 5]), random.choice([2, 3, -2]); s = [a * r ** i for i in range(4)]; nx = a * r ** 4
    else:
        c = random.randint(0, 3); s = [(i + 1) ** 2 + c for i in range(4)]; nx = 25 + c
    b1.add(L, f'ما الحد التالي في النمط: {E("، ".join(n(x) for x in s))} ، ... ؟', n(nx), [n(nx + 1), n(nx - 2), n(s[-1] * 2) if s[-1] * 2 != nx else n(nx + 3)], 'نكتشف القاعدة من الحدود المعطاة (تبرير استقرائي).')
def t_deduct(L):
    x = random.randint(2, 9); a = random.randint(2, 6); b_ = random.randint(1, 15); c = a * x + b_
    b1.add(L, f'في البرهان الجبري لحل المعادلة {E(f"{a}x + {b_} = {c}")} ، ما قيمة x ؟', str(x), [str(x + 1), str(c - b_), str(x - 1)], f'نطرح {b_} من الطرفين (خاصية الطرح) ثم نقسم على {a} (خاصية القسمة).')
fill(b1, L, M1T[0], [t_truth, t_pattern, t_deduct])

L = M1[1]
concept(b1, L, [
 ('الزاويتان المتكاملتان مجموع قياسيهما:', '180°', ['90°', '360°', '270°'], 'تعريف التكامل.'),
 ('الزاويتان المتتامتان مجموع قياسيهما:', '90°', ['180°', '45°', '360°'], 'تعريف التتام.'),
 ('الزاويتان المتقابلتان بالرأس:', 'متطابقتان', ['متكاملتان دائماً', 'متتامتان دائماً', 'مجموعهما 360°'], 'نظرية الزاويتين المتقابلتين بالرأس.'),
 ('إذا قطع قاطع مستقيمين متوازيين فإن الزاويتين المتبادلتين داخلياً:', 'متطابقتان', ['متكاملتان', 'متتامتان', 'غير مرتبطتين'], 'مسلمة التوازي.'),
 ('إذا قطع قاطع مستقيمين متوازيين فإن الزاويتين المتحالفتين (الداخليتين في جهة واحدة):', 'متكاملتان', ['متطابقتان', 'متتامتان', 'قائمتان'], 'مجموعهما 180°.'),
 ('يمر بنقطتين مختلفتين:', 'مستقيم واحد فقط', ['مستقيمان', 'عدد لا نهائي من المستقيمات', 'لا يمر بهما مستقيم'], 'مسلمة.'),
 ('إذا تقاطع مستويان فإنهما يتقاطعان في:', 'مستقيم', ['نقطة', 'مستوى', 'لا يتقاطعان'], 'مسلمة.'),
 ('المستقيمان المتعامدان يكوّنان:', 'أربع زوايا قائمة', ['زاويتين حادتين', 'زاويتين منفرجتين', 'زاوية مستقيمة واحدة'], 'تعريف التعامد.'),
])
def t_comp(L):
    a = random.randint(12, 78); k = random.choice(['c', 's'])
    if k == 'c': b1.add(L, f'ما قياس الزاوية المتتامة لزاوية قياسها {a}° ؟', f'{90-a}°', [f'{180-a}°', f'{a}°', f'{abs(90-2*a)}°' if abs(90 - 2 * a) != 90 - a else f'{90-a+10}°'], f'90 − {a}.')
    else:
        a = random.randint(20, 160); b1.add(L, f'ما قياس الزاوية المكملة لزاوية قياسها {a}° ؟', f'{180-a}°', [f'{abs(90-a)}°', f'{a}°', f'{360-a}°'], f'180 − {a}.')
def t_linpair(L):
    x = random.randint(10, 30); a, b_ = random.choice([(2, 3), (3, 2), (1, 4), (4, 1), (2, 5)])
    c = random.randint(-20, 20); d = 180 - (a * x + c) - b_ * x
    expr1 = poly([a, c]); expr2 = poly([b_, d])
    b1.add(L, f'زاويتان متجاورتان على مستقيم (زوج خطي) قياساهما {E(f"({expr1})°")} و {E(f"({expr2})°")} ، ما قيمة x ؟', str(x), [str(x + 2), str(x - 3), str(x + 5)], f'مجموعهما 180°: {a+b_}x {sg(c+d)} = 180.')
def t_vert(L):
    x = random.randint(5, 25); a = random.randint(2, 5); b_ = random.randint(1, a - 1) if a > 1 else 1
    c = random.randint(5, 30); d = (a - b_) * x + c
    b1.add(L, f'زاويتان متقابلتان بالرأس قياساهما {E(f"({poly([a, c])})°")} و {E(f"({poly([b_, d])})°")} ، ما قيمة x ؟', str(x), [str(x + 1), str(x * 2), str(abs(x - 4))], f'المتقابلتان بالرأس متطابقتان: {a}x + {c} = {b_}x + {d}.')
def t_seg(L):
    a = random.randint(3, 12); b_ = random.randint(3, 12); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'النقطة B تقع بين A و C ، إذا كان AB = {a} و BC = {b_} ، فما AC ؟', str(a + b_), [str(abs(a - b_)), str(a * b_), str(a + b_ + 2)], 'مسلمة جمع القطع المستقيمة.')
    else: b1.add(L, f'M منتصف القطعة AB ، إذا كان AM = {a} ، فما طول AB ؟', str(2 * a), [str(a), str(a // 2 if a > 3 else a + 1), str(3 * a)], 'المنتصف يقسم القطعة إلى نصفين متطابقين.')
def t_parallel(L):
    a = random.randint(35, 145); k = random.choice(['alt', 'co', 'corr'])
    v = {'alt': a, 'corr': a, 'co': 180 - a}[k]; nm = {'alt': 'المتبادلة داخلياً معها', 'corr': 'المناظرة لها', 'co': 'المتحالفة معها (الداخلية في جهة واحدة)'}[k]
    b1.add(L, f'قطع قاطع مستقيمين متوازيين، إذا كان قياس إحدى الزوايا {a}° ، فما قياس الزاوية {nm} ؟', f'{v}°', [f'{180-v}°' if 180 - v != v else f'{v+10}°', f'{abs(90-v)}°' if abs(90 - v) not in (v, 180 - v) else '45°', f'{v//2}°'], 'خواص الزوايا الناتجة عن قاطع لمستقيمين متوازيين.')
fill(b1, L, M1T[1], [t_comp, t_linpair, t_vert, t_seg, t_parallel])

L = M1[2]
concept(b1, L, [
 ('المستقيمان المتوازيان (غير الرأسيين) لهما:', 'الميل نفسه', ['ميلان حاصل ضربهما −1', 'ميلان مجموعهما صفر', 'ميلان متعاكسان'], 'التوازي يعني تساوي الميل.'),
 ('حاصل ضرب ميلي مستقيمين متعامدين (غير رأسيين):', '−1', ['1', '0', 'غير معرف'], 'كل منهما مقلوب الآخر بإشارة مخالفة.'),
 ('ميل المستقيم الأفقي:', 'صفر', ['غير معرف', '1', '−1'], 'لا تغير في y.'),
 ('ميل المستقيم الرأسي:', 'غير معرف', ['صفر', '1', 'لا نهائي موجب'], 'التغير في x يساوي صفراً.'),
 ('في المعادلة y = mx + b يمثل b :', 'المقطع الصادي', ['الميل', 'المقطع السيني', 'طول المستقيم'], 'صيغة الميل والمقطع.'),
])
def t_slope(L):
    x1, y1 = random.randint(-5, 5), random.randint(-5, 5); dx = random.choice([1, 2, 3, 4, -2]); m = Fr(random.choice([-3, -2, -1, 1, 2, 3, 4]), random.choice([1, 1, 2]))
    x2 = x1 + dx; y2 = y1 + m * dx
    if y2.denominator != 1: return
    y2 = int(y2)
    b1.add(L, f'ما ميل المستقيم المار بالنقطتين {E(f"({n(x1)}, {n(y1)})")} و {E(f"({n(x2)}, {n(y2)})")} ؟', n(m), [n(-m), n(1 / m) if m != 0 else '1', n(m + 1)], f'm = (y₂ − y₁)/(x₂ − x₁) = ({n(y2)} − {n(y1)})/({n(x2)} − {n(x1)}).')
def t_mid(L):
    x1, y1, x2, y2 = [random.randint(-8, 8) * 2 for _ in range(4)]; x1 += random.choice([0, 2])
    mx, my = Fr(x1 + x2, 2), Fr(y1 + y2, 2)
    b1.add(L, f'إحداثيا نقطة منتصف القطعة الواصلة بين {E(f"({n(x1)}, {n(y1)})")} و {E(f"({n(x2)}, {n(y2)})")} :', E(f'({n(mx)}, {n(my)})'), [E(f'({n(my)}, {n(mx)})'), E(f'({n(x2-x1)}, {n(y2-y1)})'), E(f'({n(mx+1)}, {n(my-1)})')], 'نجد متوسط الإحداثيات.')
def t_dist(L):
    x1, y1 = random.randint(-6, 6), random.randint(-6, 6); dx, dy = random.choice([(3, 4), (6, 8), (5, 12), (8, 15), (1, 1), (2, 4), (1, 3)])
    d2 = dx * dx + dy * dy
    b1.add(L, f'ما المسافة بين النقطتين {E(f"({n(x1)}, {n(y1)})")} و {E(f"({n(x1+dx)}, {n(y1+dy)})")} ؟', sqrt_s(d2), [str(dx + dy), sqrt_s(d2 + 3), str(d2)], f'd = √({dx}² + {dy}²) = √{d2}.')
def t_eqline(L):
    m = random.choice([-3, -2, -1, 2, 3, 4]); x0, y0 = random.randint(-3, 4), random.randint(-5, 5); bb = y0 - m * x0
    b1.add(L, f'معادلة المستقيم الذي ميله {n(m)} ويمر بالنقطة {E(f"({n(x0)}, {n(y0)})")} :', E('y = ' + poly([m, bb])), [E('y = ' + poly([m, -bb])) if bb else E('y = ' + poly([m, 1])), E('y = ' + poly([-m, bb])), E('y = ' + poly([m, y0])) if y0 != bb else E('y = ' + poly([m, bb + 2]))], f'y − {n(y0)} = {n(m)}(x − {n(x0)}).')
def t_perp(L):
    a, b_ = random.choice([(2, 1), (3, 1), (1, 2), (3, 2), (4, 1), (2, 3)]); sgn = random.choice([1, -1]); m = Fr(sgn * a, b_); k = random.choice(['par', 'perp'])
    v = m if k == 'par' else -1 / m
    b1.add(L, f'ميل المستقيم {"الموازي" if k=="par" else "العمودي على"} المستقيم الذي ميله {n(m)} يساوي:', n(v), [n(-m) if k == 'par' else n(m), n(1 / m) if k == 'par' else n(1 / m), n(-1 / m) if k == 'par' else n(-m)], 'المتوازيان: الميل نفسه، والمتعامدان: حاصل ضرب الميلين −1.')
def t_stdslope(L):
    a, b_ = random.choice([(2, 3), (4, 2), (3, -1), (1, 4), (6, 3), (5, -2)]); c = random.randint(1, 12)
    m = Fr(-a, b_)
    b1.add(L, f'ما ميل المستقيم {E(f"{a}x {sg(b_)}y = {c}")} ؟', n(m), [n(-m), n(Fr(b_, a)), n(Fr(c, b_))], f'نكتبها على صورة y = mx + b ← m = −a/b = −{a}/{n(b_)}.')
fill(b1, L, M1T[2], [t_slope, t_mid, t_dist, t_eqline, t_perp, t_stdslope])

L = M1[3]
concept(b1, L, [
 ('مجموع قياسات زوايا المثلث الداخلية:', '180°', ['360°', '90°', '270°'], 'نظرية مجموع زوايا المثلث.'),
 ('قياس الزاوية الخارجية للمثلث يساوي:', 'مجموع قياسي الزاويتين الداخليتين البعيدتين', ['قياس الزاوية المجاورة', '180° دائماً', 'الفرق بين الزاويتين البعيدتين'], 'نظرية الزاوية الخارجية.'),
 ('في المثلث المتطابق الضلعين تكون زاويتا القاعدة:', 'متطابقتين', ['متكاملتين', 'قائمتين', 'مختلفتين دائماً'], 'نظرية المثلث المتطابق الضلعين.'),
 ('حالات تطابق المثلثات تشمل:', 'SSS و SAS و ASA و AAS', ['SSA و AAA', 'AAA فقط', 'SSA فقط'], 'AAA تعطي تشابهاً لا تطابقاً.'),
 ('نقطة تلاقي منصفات زوايا المثلث هي مركز:', 'الدائرة الداخلية', ['الدائرة الخارجية', 'الثقل', 'الارتفاعات'], 'تبعد بعداً متساوياً عن الأضلاع.'),
 ('نقطة تلاقي متوسطات المثلث تسمى:', 'مركز الثقل (المركز المتوسط)', ['مركز الدائرة الخارجية', 'ملتقى الارتفاعات', 'مركز الدائرة الداخلية'], 'تقسم كل متوسط بنسبة 2:1 من الرأس.'),
 ('نقطة تلاقي الأعمدة المنصفة لأضلاع المثلث هي مركز:', 'الدائرة الخارجية', ['الدائرة الداخلية', 'الثقل', 'الارتفاعات'], 'تبعد بعداً متساوياً عن الرؤوس.'),
 ('في أي مثلث، الضلع الأطول يقابل:', 'الزاوية الأكبر', ['الزاوية الأصغر', 'الزاوية القائمة دائماً', 'أي زاوية'], 'علاقة الأضلاع بالزوايا.'),
])
def t_third(L):
    a, b_ = random.randint(25, 90), random.randint(20, 80)
    if a + b_ >= 175: return
    c = 180 - a - b_
    b1.add(L, f'في المثلث ABC ، إذا كان m∠A = {a}° و m∠B = {b_}° ، فإن m∠C يساوي:', f'{c}°', [f'{a+b_}°', f'{abs(a-b_)}°' if abs(a - b_) != c else f'{c+10}°', f'{360-a-b_}°'], f'180 − ({a} + {b_}).', svg_triangle([f'{a}°', f'{b_}°', '؟']))
def t_ext(L):
    a, b_ = random.randint(25, 80), random.randint(25, 80)
    b1.add(L, f'زاويتان داخليتان في مثلث قياساهما {a}° و {b_}° ، ما قياس الزاوية الخارجية المجاورة للزاوية الثالثة؟', f'{a+b_}°', [f'{180-a-b_}°', f'{abs(a-b_)}°', f'{360-a-b_}°'], 'الزاوية الخارجية = مجموع الداخليتين البعيدتين.')
def t_iso(L):
    v = random.choice([20, 30, 40, 50, 70, 80, 100, 110, 120]); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'مثلث متطابق الضلعين قياس زاوية رأسه {v}° ، ما قياس كل من زاويتي القاعدة؟', f'{n(Fr(180-v,2))}°', [f'{v}°', f'{180-v}°', f'{n(Fr(v,2))}°'], f'(180 − {v}) ÷ 2.')
    else:
        v = random.choice([30, 35, 40, 45, 50, 55, 65, 70, 75]); b1.add(L, f'مثلث متطابق الضلعين قياس إحدى زاويتي قاعدته {v}° ، ما قياس زاوية الرأس؟', f'{180-2*v}°', [f'{v}°', f'{180-v}°', f'{90-v}°' if 90 - v != 180 - 2 * v else f'{v+10}°'], f'180 − 2 × {v}.')
def t_pyth(L):
    a, b_, c = random.choice([(3, 4, 5), (5, 12, 13), (6, 8, 10), (8, 15, 17), (9, 12, 15), (7, 24, 25), (12, 16, 20)]); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'مثلث قائم الزاوية طولا ساقيه {a} و {b_} ، ما طول الوتر؟', str(c), [str(a + b_), str(c + 1), str(abs(b_ - a) + 2)], f'c = √({a}² + {b_}²).')
    else: b1.add(L, f'مثلث قائم الزاوية طول وتره {c} وطول أحد ساقيه {a} ، ما طول الساق الأخرى؟', str(b_), [str(c - a), str(c + a), str(b_ + 1)], f'√({c}² − {a}²).')
def t_special(L):
    s = random.choice([2, 3, 4, 5, 6, 8, 10]); k = random.choice(['45', '30h', '30l'])
    if k == '45': b1.add(L, f'مثلث قائم متطابق الضلعين (45°-45°-90°) طول ساقه {s} ، ما طول الوتر؟', f'{s}√2', [f'{s}√3', f'{2*s}', f'{s}'], 'الوتر = الساق × √2.')
    elif k == '30h': b1.add(L, f'في مثلث 30°-60°-90° ، إذا كان طول الضلع المقابل للزاوية 30° يساوي {s} ، فما طول الوتر؟', str(2 * s), [f'{s}√3', f'{s}√2', str(s)], 'الوتر = ضعف الضلع المقابل لـ 30°.')
    else: b1.add(L, f'في مثلث 30°-60°-90° ، إذا كان طول الضلع المقابل للزاوية 30° يساوي {s} ، فما طول الضلع المقابل للزاوية 60° ؟', f'{s}√3', [str(2 * s), f'{s}√2', f'{n(Fr(s,2))}'], 'الضلع المقابل لـ 60° = الضلع الأقصر × √3.')
def t_ineq(L):
    a, b_ = random.randint(3, 12), random.randint(3, 12)
    lo, hi = abs(a - b_), a + b_
    b1.add(L, f'مثلث طولا ضلعين فيه {a} و {b_} ، أي مما يلي يمكن أن يكون طول الضلع الثالث؟', str(lo + 1), [str(hi), str(hi + 2), str(lo) if lo > 0 else str(hi + 5)], f'نظرية متباينة المثلث: {lo} < الضلع الثالث < {hi}.')
fill(b1, L, M1T[3], [t_third, t_ext, t_iso, t_pyth, t_special, t_ineq])

L = M1[4]
concept(b1, L, [
 ('مجموع قياسات الزوايا الخارجية لأي مضلع محدب (زاوية عند كل رأس):', '360°', ['180°', '540°', 'يعتمد على عدد الأضلاع'], 'ثابت لكل المضلعات المحدبة.'),
 ('في متوازي الأضلاع تكون الزاويتان المتتاليتان:', 'متكاملتين', ['متطابقتين دائماً', 'متتامتين', 'قائمتين دائماً'], 'لأن الضلعين المتقابلين متوازيان.'),
 ('قطرا متوازي الأضلاع:', 'ينصف كل منهما الآخر', ['متعامدان دائماً', 'متطابقان دائماً', 'لا يتقاطعان'], 'خاصية متوازي الأضلاع.'),
 ('قطرا المعين:', 'متعامدان', ['متطابقان دائماً', 'متوازيان', 'لا يتقاطعان'], 'وينصف كل منهما زاويتي الرأسين.'),
 ('قطرا المستطيل:', 'متطابقان', ['متعامدان دائماً', 'غير متطابقين', 'متوازيان'], 'خاصية المستطيل.'),
 ('الشكل الرباعي الذي له زوج واحد فقط من الأضلاع المتوازية:', 'شبه المنحرف', ['متوازي الأضلاع', 'المعين', 'المربع'], 'الضلعان المتوازيان هما القاعدتان.'),
 ('الشكل الرباعي الذي أضلاعه متطابقة وزواياه قوائم:', 'المربع', ['المعين', 'المستطيل', 'شبه المنحرف'], 'مستطيل ومعين معاً.'),
])
def t_intsum(L):
    s = random.choice([5, 6, 7, 8, 9, 10, 12, 15, 20])
    b1.add(L, f'مجموع قياسات الزوايا الداخلية لمضلع محدب عدد أضلاعه {s} :', f'{(s-2)*180}°', [f'{s*180}°', f'{(s-1)*180}°', f'{(s-3)*180}°'], f'(n − 2) × 180 = ({s} − 2) × 180.')
def t_regint(L):
    s = random.choice([5, 6, 8, 9, 10, 12, 15, 18, 20, 36])
    a = Fr((s - 2) * 180, s)
    b1.add(L, f'قياس الزاوية الداخلية لمضلع منتظم عدد أضلاعه {s} :', f'{n(a)}°', [f'{n(Fr(360,s))}°', f'{(s-2)*180}°', f'{n(a+10)}°'], f'({s} − 2) × 180 ÷ {s}.')
def t_sides(L):
    s = random.choice([5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 36]); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'مضلع منتظم قياس زاويته الخارجية {n(Fr(360,s))}° ، كم عدد أضلاعه؟', str(s), [str(s + 2), str(s - 2), str(2 * s)], f'n = 360 ÷ {n(Fr(360,s))}.')
    else: b1.add(L, f'مضلع منتظم قياس زاويته الداخلية {n(Fr((s-2)*180,s))}° ، كم عدد أضلاعه؟', str(s), [str(s + 2), str(s - 2), str(2 * s)], f'الزاوية الخارجية = 180 − {n(Fr((s-2)*180,s))} = {n(Fr(360,s))} ← n = 360 ÷ {n(Fr(360,s))}.')
def t_diag(L):
    s = random.choice([5, 6, 7, 8, 10, 12])
    b1.add(L, f'عدد أقطار مضلع محدب عدد أضلاعه {s} :', str(s * (s - 3) // 2), [str(s * (s - 3)), str(s - 3), str(s * (s - 1) // 2)], 'عدد الأقطار = n(n − 3)/2.')
def t_para(L):
    a = random.randint(40, 140); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'في متوازي الأضلاع ABCD ، إذا كان m∠A = {a}° ، فما m∠B ؟', f'{180-a}°', [f'{a}°', f'{360-a}°', f'{abs(90-a)}°' if abs(90 - a) != 180 - a else '45°'], 'الزاويتان المتتاليتان متكاملتان.')
    else: b1.add(L, f'في متوازي الأضلاع ABCD ، إذا كان m∠A = {a}° ، فما m∠C ؟', f'{a}°', [f'{180-a}°', f'{360-a}°', f'{2*a}°'], 'الزاويتان المتقابلتان متطابقتان.')
def t_trap(L):
    a, b_ = random.randint(4, 20), random.randint(4, 20)
    if a == b_: return
    b1.add(L, f'شبه منحرف طولا قاعدتيه {a} و {b_} ، ما طول قطعته المتوسطة؟', n(Fr(a + b_, 2)), [str(a + b_), str(abs(a - b_)), n(Fr(a * b_, a + b_))], 'القطعة المتوسطة = نصف مجموع القاعدتين.')
def t_rhomb(L):
    d1, d2 = random.choice([6, 8, 10, 12]), random.choice([4, 6, 8, 14])
    b1.add(L, f'معين طولا قطريه {d1} و {d2} ، ما مساحته؟', str(d1 * d2 // 2), [str(d1 * d2), str(d1 + d2), str(d1 * d2 // 4) if d1 * d2 % 4 == 0 else str(d1 * d2 + 2)], 'مساحة المعين = نصف حاصل ضرب القطرين.')
fill(b1, L, M1T[4], [t_intsum, t_regint, t_sides, t_diag, t_para, t_trap, t_rhomb])

L = M1[5]
concept(b1, L, [
 ('يتشابه مثلثان إذا تطابقت فيهما:', 'زاويتان', ['زاوية واحدة', 'ضلع واحد', 'ضلعان فقط'], 'مسلمة التشابه AA.'),
 ('النسبة بين محيطي مضلعين متشابهين تساوي:', 'معامل التشابه', ['مربع معامل التشابه', 'مكعب معامل التشابه', 'الجذر التربيعي لمعامل التشابه'], 'المحيطات تتناسب خطياً.'),
 ('النسبة بين مساحتي مضلعين متشابهين تساوي:', 'مربع معامل التشابه', ['معامل التشابه', 'مكعب معامل التشابه', 'ضعف معامل التشابه'], 'المساحة بعدان.'),
 ('إذا وازى مستقيم أحد أضلاع مثلث وقطع الضلعين الآخرين فإنه:', 'يقسمهما إلى قطع متناسبة', ['ينصفهما دائماً', 'يعامدهما', 'لا يقطعهما'], 'نظرية التناسب في المثلث.'),
 ('منصف الزاوية الداخلية في المثلث يقسم الضلع المقابل:', 'بنسبة طولي الضلعين الآخرين', ['إلى نصفين دائماً', 'بنسبة 1:2 دائماً', 'بنسبة الزاويتين'], 'نظرية منصف زاوية المثلث.'),
])
def t_scale(L):
    k = random.choice([2, 3, Fr(3, 2), Fr(5, 2), 4]); s = random.choice([4, 6, 8, 10, 12])
    b1.add(L, f'مضلعان متشابهان معامل التشابه بين الكبير والصغير {n(k)} ، إذا كان طول ضلع في الصغير {s} ، فما طول الضلع المناظر له في الكبير؟', n(k * s), [n(s + k), n(s / Fr(k)), n(k * k * s)], f'{s} × {n(k)}.')
def t_area(L):
    k = random.choice([2, 3, 4, 5]); A = random.choice([5, 8, 10, 12, 20]); t = random.choice(['a', 'p'])
    if t == 'a': b1.add(L, f'مضلعان متشابهان معامل التشابه بينهما {k} ، إذا كانت مساحة الصغير {A} ، فما مساحة الكبير؟', str(A * k * k), [str(A * k), str(A * k ** 3), str(A + k)], 'نسبة المساحات = مربع معامل التشابه.')
    else: b1.add(L, f'مضلعان متشابهان النسبة بين مساحتيهما {k*k}:1 ، ما النسبة بين محيطيهما؟', f'{k}:1', [f'{k*k}:1', f'{k**3}:1', f'{2*k}:1'], 'نسبة المحيطات = الجذر التربيعي لنسبة المساحات.')
def t_prop(L):
    a, b_ = random.randint(2, 9), random.randint(2, 9); k = random.choice([2, 3, 4])
    if a == b_: return
    b1.add(L, f'إذا كان ΔABC ∼ ΔDEF ، و AB = {a} ، DE = {a*k} ، BC = {b_} ، فما EF ؟', str(b_ * k), [str(b_ + a * k - a), str(a * b_), n(Fr(b_, k))], f'معامل التشابه {k} ← EF = {b_} × {k}.')
def t_shadow(L):
    h = random.choice([1.5, 2, 1.8, 1.6]); sh = random.choice([2, 3, 1.2, 0.8]); tsh = random.choice([10, 12, 15, 20, 24])
    H = h * tsh / sh
    if abs(H * 10 - round(H * 10)) > 1e-6: return
    b1.add(L, f'شخص طوله {f(h)} m ظله {f(sh)} m ، وفي الوقت نفسه كان ظل مبنى {tsh} m ، ما ارتفاع المبنى؟', f'{f(H)} m', [f'{f(tsh*sh/h,2)} m', f'{f(tsh+h)} m', f'{f(H*2)} m'], f'التشابه: {f(h)}/{f(sh)} = H/{tsh}.')
def t_tri_prop(L):
    a, b_, c = random.choice([(4, 6, 6), (3, 5, 6), (2, 4, 3), (6, 9, 4), (5, 10, 3)])
    x = Fr(b_ * c, a)
    b1.add(L, f'في ΔABC ، المستقيم DE يوازي BC حيث D على AB و E على AC ، إذا كان AD = {a} ، DB = {b_} ، AE = {c} ، فما EC ؟', n(x), [n(Fr(a * c, b_)), n(x + 1), str(b_)], f'AD/DB = AE/EC ← {a}/{b_} = {c}/EC.')
fill(b1, L, M1T[5], [t_scale, t_area, t_prop, t_shadow, t_tri_prop])

L = M1[6]
concept(b1, L, [
 ('التحويل الذي يحافظ على الأطوال وقياسات الزوايا يسمى:', 'تحويلاً متطابقاً (تساوي القياس)', ['تمدداً', 'تشابهاً فقط', 'تحويلاً غير متطابق'], 'مثل الانعكاس والانسحاب والدوران.'),
 ('التمدد بمعامل k > 1 يُنتج صورة:', 'مكبرة', ['مصغرة', 'مطابقة', 'مقلوبة دائماً'], 'إذا كان 0 < k < 1 تكون مصغرة.'),
 ('عدد محاور التماثل في المربع:', '4', ['2', '1', '8'], 'قطران ومستقيمان يصلان منتصفي ضلعين متقابلين.'),
 ('رتبة التماثل الدوراني للمسدس المنتظم:', '6', ['3', '2', '12'], 'يطابق نفسه 6 مرات في دورة كاملة.'),
])
def t_trans(L):
    x, y = random.randint(-6, 6), random.randint(-6, 6); k = random.choice(['tr', 'rx', 'ry', 'rxy', 'r90', 'r180', 'r270', 'dil'])
    if k == 'tr':
        a, b_ = random.randint(-5, 5), random.randint(-5, 5)
        r, w = (x + a, y + b_), [(x - a, y - b_), (x + b_, y + a), (x + a, y - b_)]; d = f'بالانسحاب {E(f"(x, y) → (x {sg(a)}, y {sg(b_)})")}'
    elif k == 'rx': r, w, d = (x, -y), [(-x, y), (-x, -y), (y, x)], 'بالانعكاس حول المحور x'
    elif k == 'ry': r, w, d = (-x, y), [(x, -y), (-x, -y), (y, x)], 'بالانعكاس حول المحور y'
    elif k == 'rxy': r, w, d = (y, x), [(-y, -x), (x, -y), (-x, y)], f'بالانعكاس حول المستقيم {E("y = x")}'
    elif k == 'r90': r, w, d = (-y, x), [(y, -x), (-x, -y), (y, x)], 'بالدوران 90° عكس اتجاه عقارب الساعة حول نقطة الأصل'
    elif k == 'r180': r, w, d = (-x, -y), [(-y, x), (x, -y), (y, -x)], 'بالدوران 180° حول نقطة الأصل'
    elif k == 'r270': r, w, d = (y, -x), [(-y, x), (-x, -y), (-y, -x)], 'بالدوران 270° عكس اتجاه عقارب الساعة حول نقطة الأصل'
    else:
        c = random.choice([2, 3, Fr(1, 2)]); r, w, d = (c * x, c * y), [(x + c, y + c), (x / Fr(c), y / Fr(c)), (c * x, y)], f'بالتمدد الذي مركزه نقطة الأصل ومعامله {n(c)}'
    fmt = lambda p: E(f'({n(p[0])}, {n(p[1])})')
    b1.add(L, f'صورة النقطة {fmt((x, y))} {d} هي:', fmt(r), [fmt(p) for p in w], 'نطبق قاعدة التحويل على الإحداثيين.')
fill(b1, L, M1T[6], [t_trans])

L = M1[7]
concept(b1, L, [
 ('قياس الزاوية المحيطية يساوي:', 'نصف قياس القوس المقابل لها', ['قياس القوس المقابل لها', 'ضعف قياس القوس', 'قياس الزاوية المركزية المجاورة'], 'نظرية الزاوية المحيطية.'),
 ('الزاوية المحيطية المرسومة في نصف دائرة:', 'قائمة', ['حادة', 'منفرجة', 'مستقيمة'], 'تقابل قوساً قياسه 180°.'),
 ('المماس للدائرة يكون عمودياً على:', 'نصف القطر عند نقطة التماس', ['الوتر', 'القطر الموازي له', 'أي نصف قطر'], 'نظرية المماس.'),
 ('القطعتان المماستان المرسومتان من نقطة خارج الدائرة:', 'متطابقتان', ['متعامدتان', 'متوازيتان', 'إحداهما ضعف الأخرى'], 'نظرية المماسين.'),
 ('في الشكل الرباعي الدائري تكون الزاويتان المتقابلتان:', 'متكاملتين', ['متطابقتين', 'متتامتين', 'قائمتين دائماً'], 'مجموعهما 180°.'),
])
def t_insc(L):
    arc = random.choice([40, 60, 80, 100, 120, 140, 160, 70, 110]); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'زاوية محيطية تقابل قوساً قياسه {arc}° ، ما قياسها؟', f'{arc//2}°', [f'{arc}°', f'{2*arc}°', f'{180-arc}°'], 'المحيطية = نصف القوس المقابل.', svg_circle_angle('', f'{arc}°', True, arc))
    else: b1.add(L, f'زاوية مركزية قياسها {arc}° ، ما قياس القوس الأصغر المقابل لها؟', f'{arc}°', [f'{arc//2}°', f'{2*arc}°', f'{360-arc}°'], 'قياس القوس = قياس الزاوية المركزية.', svg_circle_angle('M', '؟', False, arc))
def t_arclen(L):
    r = random.choice([3, 6, 9, 12, 18]); a = random.choice([30, 60, 90, 120, 45, 150])
    Lr = Fr(2 * r * a, 360); Ar = Fr(r * r * a, 360); k = random.choice([0, 1])
    if k == 0: b1.add(L, f'طول القوس المقابل لزاوية مركزية {a}° في دائرة نصف قطرها {r} :', f'{n(Lr)}π', [f'{n(Lr*2)}π', f'{n(Ar)}π' if Ar != Lr else f'{n(Lr+1)}π', f'{n(Lr/2)}π'], f'({a}/360) × 2π × {r}.')
    else: b1.add(L, f'مساحة القطاع الدائري الذي زاويته المركزية {a}° في دائرة نصف قطرها {r} :', f'{n(Ar)}π', [f'{n(Lr)}π' if Lr != Ar else f'{n(Ar+1)}π', f'{n(Ar*2)}π', f'{r*r}π'], f'({a}/360) × π × {r}².')
def t_circeq(L):
    h, k_, r = random.randint(-5, 5), random.randint(-5, 5), random.randint(1, 7)
    ex = lambda v, var: f'({var} {sg(-v)})²' if v else f'{var}²'
    eq = f'{ex(h,"x")} + {ex(k_,"y")} = {r*r}'
    b1.add(L, f'مركز ونصف قطر الدائرة {E(eq)} :', E(f'({n(h)}, {n(k_)}) ، r = {r}'), [E(f'({n(-h)}, {n(-k_)}) ، r = {r}') if (h or k_) else E(f'(1, 1) ، r = {r}'), E(f'({n(h)}, {n(k_)}) ، r = {r*r}'), E(f'({n(-h)}, {n(-k_)}) ، r = {r*r}') if (h or k_) else E(f'(0, 0) ، r = {r+1}')], 'الصورة القياسية (x − h)² + (y − k)² = r².')
def t_chords(L):
    a, b_, c = random.choice([(4, 6, 3), (2, 9, 3), (5, 8, 4), (3, 8, 6), (6, 4, 8)])
    x = Fr(a * b_, c)
    b1.add(L, f'وتران متقاطعان داخل دائرة، طولا جزأي الأول {a} و {b_} ، وطول أحد جزأي الثاني {c} . ما طول الجزء الآخر؟', n(x), [n(x + 1), n(Fr(a + b_ - c)), n(Fr(c * b_, a)) if Fr(c * b_, a) != x else n(x + 2)], f'{a} × {b_} = {c} × x.')
def t_cyc(L):
    a = random.randint(50, 130)
    b1.add(L, f'شكل رباعي دائري ABCD فيه m∠A = {a}° ، ما m∠C ؟', f'{180-a}°', [f'{a}°', f'{360-a}°', f'{abs(90-a)}°' if abs(90 - a) not in (a, 180 - a) else '30°'], 'الزاويتان المتقابلتان في الرباعي الدائري متكاملتان.')
fill(b1, L, M1T[7], [t_insc, t_arclen, t_circeq, t_chords, t_cyc])

# ================================================================= رياضيات 2
M2 = ['الأعداد الحقيقية والدوال', 'دوال خاصة', 'المتباينات', 'المصفوفات', 'الأعداد المركبة والمعادلة التربيعية', 'كثيرات الحدود', 'العمليات على الدوال',
      'الدالة الجذرية', 'العلاقات والدوال النسبية', 'المتتابعات والمتسلسلات', 'نظرية ذات الحدين', 'الاحتمالات', 'حساب المثلثات']
M2T = [20, 15, 15, 25, 25, 25, 20, 15, 15, 25, 10, 20, 20]
b2 = Bank()

L = M2[0]
concept(b2, L, [
 ('العدد √2 ينتمي إلى مجموعة الأعداد:', 'غير النسبية', ['النسبية', 'الصحيحة', 'الطبيعية'], 'لا يمكن كتابته على صورة كسر.'),
 ('الاختبار الذي يحدد ما إذا كان التمثيل البياني دالة هو:', 'اختبار الخط الرأسي', ['اختبار الخط الأفقي', 'اختبار المحور x', 'اختبار التماثل'], 'لا يقطع أي خط رأسي التمثيل في أكثر من نقطة.'),
 ('مجموعة المساقط الأولى للأزواج المرتبة في العلاقة تسمى:', 'المجال', ['المدى', 'المقابل', 'الصورة'], 'المدى مجموعة المساقط الثانية.'),
])
def t_set(L):
    d = {'−7': 'الأعداد الصحيحة', '√49': 'الأعداد الطبيعية', '3/4': 'الأعداد النسبية', 'π': 'الأعداد غير النسبية', '√10': 'الأعداد غير النسبية', '0': 'الأعداد الكلية', '−√16': 'الأعداد الصحيحة', '0.25': 'الأعداد النسبية', '√8': 'الأعداد غير النسبية'}
    k = random.choice(list(d)); v = d[k]
    b2.add(L, f'أصغر مجموعة ينتمي إليها العدد {E(k)} من المجموعات التالية:', v, [x for x in ['الأعداد الطبيعية', 'الأعداد الكلية', 'الأعداد الصحيحة', 'الأعداد النسبية', 'الأعداد غير النسبية'] if x != v][:3], 'نبسّط العدد ثم نحدد مجموعته.')
def t_feval(L):
    cs = [random.choice([1, 2, 3, -1, -2]), random.randint(-5, 5), random.randint(-6, 6)]; x = random.randint(-3, 4)
    v = peval(cs, x)
    b2.add(L, f'إذا كانت {E("f(x) = " + poly(cs))} ، فما قيمة {E(f"f({n(x)})")} ؟', n(v), [n(peval(cs, -x)) if peval(cs, -x) != v else n(v + 2), n(v + 3), n(cs[0] * x + cs[1] + cs[2])  if cs[0] * x + cs[1] + cs[2] != v else n(v - 4)], 'نعوّض قيمة x في القاعدة.')
def t_dom(L):
    pts = random.sample(range(-5, 8), 3); ys = random.sample(range(-4, 9), 3)
    rel = '{' + '، '.join(f'({n(a)}, {n(b)})' for a, b in zip(pts, ys)) + '}'
    k = random.choice([0, 1])
    s = lambda v: E('{' + '، '.join(n(x) for x in sorted(v)) + '}')
    if k == 0: b2.add(L, f'مجال العلاقة {E(rel)} :', s(pts), [s(ys), s(pts[:2] + ys[:1]), s(ys[:2] + pts[:1])], 'المجال مجموعة المساقط الأولى.')
    else: b2.add(L, f'مدى العلاقة {E(rel)} :', s(ys), [s(pts), s(pts[:2] + ys[:1]), s(ys[:2] + pts[:1])], 'المدى مجموعة المساقط الثانية.')
fill(b2, L, M2T[0], [t_set, t_feval, t_dom])

L = M2[1]
concept(b2, L, [
 ('دالة أكبر عدد صحيح [x] تعطي:', 'أكبر عدد صحيح أقل من أو يساوي x', ['أقرب عدد صحيح لـ x', 'أصغر عدد صحيح أكبر من x', 'القيمة المطلقة لـ x'], 'تُسمى دالة درجية.'),
 ('التمثيل البياني لدالة القيمة المطلقة الرئيسة على شكل:', 'حرف V', ['قطع مكافئ', 'خط مستقيم', 'دائرة'], 'رأسها نقطة الأصل.'),
])
def t_abs(L):
    a = random.randint(-6, 6); b_ = random.randint(-6, 6); x = random.randint(-5, 5)
    v = abs(x - a) + b_
    b2.add(L, f'إذا كانت {E(f"f(x) = ∣x {sg(-a)}∣ {sg(b_)}")} ، فما {E(f"f({n(x)})")} ؟', n(v), [n(x - a + b_) if x - a + b_ != v else n(v + 2), n(abs(x + a) + b_) if abs(x + a) + b_ != v else n(v - 1), n(-v) if v else '1'], 'القيمة المطلقة لا تكون سالبة.')
def t_floor(L):
    x = random.choice([2.3, 3.9, -1.5, -2.7, 0.4, 5.0, -0.2, 7.8])
    b2.add(L, f'قيمة {E(f"[{n(x)}]")} (دالة أكبر عدد صحيح):', n(math.floor(x)), [n(math.ceil(x)) if math.ceil(x) != math.floor(x) else n(x + 1), n(round(x) + 1), n(math.floor(x) - 1)], 'أكبر عدد صحيح لا يزيد على العدد.')
def t_range(L):
    a, b_ = random.randint(-5, 5), random.randint(-6, 6)
    b2.add(L, f'مدى الدالة {E(f"f(x) = ∣x {sg(-a)}∣ {sg(b_)}")} :', E(f'[{n(b_)}, ∞)'), [E(f'[{n(a)}, ∞)') if a != b_ else E(f'[{n(b_+1)}, ∞)'), E(f'(−∞, {n(b_)}]'), E('ℝ')], 'أقل قيمة للقيمة المطلقة صفر.')
def t_piece(L):
    c = random.randint(-2, 3); x = random.choice([c - 2, c + 2, c]); a, b_ = random.randint(1, 4), random.randint(-3, 5)
    v = (a * x + b_) if x < c else (x * x)
    b2.add(L, f'إذا كانت f(x) = {E(f"{a}x {sg(b_)}")} عندما {E(f"x < {n(c)}")} ، و {E("f(x) = x²")} عندما {E(f"x ≥ {n(c)}")} ، فما {E(f"f({n(x)})")} ؟', n(v), [n(x * x if x < c else a * x + b_) if (x * x if x < c else a * x + b_) != v else n(v + 1), n(v + 2), n(-v) if v else '3'], 'نختار القاعدة حسب الفترة التي تقع فيها x.')
fill(b2, L, M2T[1], [t_abs, t_floor, t_range, t_piece])

L = M2[2]
concept(b2, L, [
 ('عند ضرب طرفي متباينة في عدد سالب:', 'ينعكس اتجاه المتباينة', ['يبقى الاتجاه كما هو', 'تصبح معادلة', 'تُحذف الإشارة'], 'خاصية الضرب في المتباينات.'),
 ('القيمة العظمى أو الصغرى لدالة الهدف في البرمجة الخطية تقع عند:', 'أحد رؤوس منطقة الحل', ['منتصف منطقة الحل', 'نقطة الأصل دائماً', 'خارج منطقة الحل'], 'نعوض الرؤوس في دالة الهدف.'),
])
def t_lin(L):
    a = random.choice([2, 3, 4, 5, -2, -3]); b_ = random.randint(-9, 9); x0 = random.randint(-4, 6); c = a * x0 + b_
    op = random.choice(['<', '>', '≤', '≥']); flip = {'<': '>', '>': '<', '≤': '≥', '≥': '≤'}
    rop = op if a > 0 else flip[op]
    b2.add(L, f'حل المتباينة {E(f"{a}x {sg(b_)} {op} {n(c)}")} :', E(f'x {rop} {n(x0)}'), [E(f'x {flip[rop]} {n(x0)}'), E(f'x {rop} {n(-x0)}') if x0 else E(f'x {rop} 1'), E(f'x {rop} {n(x0+1)}')], 'نعزل x، وإذا قسمنا على عدد سالب نعكس الإشارة.')
def t_absineq(L):
    a, b_ = random.randint(-4, 5), random.randint(1, 6); k = random.choice(['<', '>'])
    if k == '<': r, w = f'{n(a-b_)} < x < {n(a+b_)}', [f'x < {n(a-b_)} أو x > {n(a+b_)}', f'{n(-a-b_)} < x < {n(-a+b_)}' if a else f'0 < x < {b_}', f'x < {n(a+b_)}']
    else: r, w = f'x < {n(a-b_)} أو x > {n(a+b_)}', [f'{n(a-b_)} < x < {n(a+b_)}', f'x > {n(a+b_)}', f'x < {n(-a-b_)} أو x > {n(-a+b_)}' if a else f'x < {n(-b_-1)} أو x > {b_+1}']
    b2.add(L, f'حل المتباينة {E(f"∣x {sg(-a)}∣ {k} {b_}")} :', E(r), [E(x) for x in w], f'{"−" + str(b_) + " < x − a < " + str(b_) if k=="<" else "x − a < −" + str(b_) + " أو x − a > " + str(b_)}، حيث a = {n(a)}.')
def t_lp(L):
    vs = random.sample([(0, 0), (4, 0), (0, 5), (3, 4), (2, 6), (6, 2), (5, 5)], 4); a, b_ = random.choice([(2, 3), (3, 1), (1, 4), (5, 2)]); k = random.choice(['max', 'min'])
    vals = [a * x + b_ * y for x, y in vs]; v = max(vals) if k == 'max' else min(vals)
    b2.add(L, f'رؤوس منطقة الحل لنظام متباينات هي: {E("، ".join(f"({x}, {y})" for x, y in vs))} . ما القيمة {"العظمى" if k=="max" else "الصغرى"} لدالة الهدف {E(f"f(x, y) = {a if a > 1 else chr(32)[:0]}x + {b_}y")} ؟', str(v), [str(x) for x in sorted(set(vals) - {v})][:3] + ['0'], 'نعوّض كل رأس في دالة الهدف.')
fill(b2, L, M2T[2], [t_lin, t_absineq, t_lp])

L = M2[3]
def mat(m): return E('[' + ' ; '.join(' '.join(n(x) for x in r) for r in m) + ']')
def t_order(L):
    r, c = random.randint(1, 4), random.randint(1, 4)
    m = [[random.randint(-5, 9) for _ in range(c)] for _ in range(r)]
    b2.add(L, f'رتبة المصفوفة {mat(m)} (الفاصلة المنقوطة تفصل الصفوف):', E(f'{r} × {c}'), [E(f'{c} × {r}') if r != c else E(f'{r} × {c+1}'), E(f'{c} × {r+1}') if (c, r + 1) != (r, c) else E(f'{c+1} × {r+1}'), E(f'{r+1} × {c}')], 'عدد الصفوف × عدد الأعمدة.')
def t_madd(L):
    A = [[random.randint(-5, 6) for _ in range(2)] for _ in range(2)]; B = [[random.randint(-5, 6) for _ in range(2)] for _ in range(2)]; k = random.choice([1, 2, 3]); op = random.choice(['+', '−'])
    R = [[k * A[i][j] + (B[i][j] if op == '+' else -B[i][j]) for j in range(2)] for i in range(2)]
    W1 = [[A[i][j] + (B[i][j] if op == '+' else -B[i][j]) for j in range(2)] for i in range(2)] if k != 1 else [[R[i][j] + (1 if i == j else 0) for j in range(2)] for i in range(2)]
    W2 = [[k * A[i][j] - (B[i][j] if op == '+' else -B[i][j]) for j in range(2)] for i in range(2)]
    W3 = [[R[j][i] for j in range(2)] for i in range(2)] if R[0][1] != R[1][0] else [[R[i][j] + 2 for j in range(2)] for i in range(2)]
    b2.add(L, f'إذا كانت A = {mat(A)} و B = {mat(B)} ، فإن {E(f"{k if k>1 else ""}A {op} B")} تساوي:', mat(R), [mat(W1), mat(W2), mat(W3)], 'نضرب في العدد ثم نجمع أو نطرح العناصر المتناظرة.')
def t_mmul(L):
    A = [[random.randint(-3, 4) for _ in range(2)] for _ in range(2)]; B = [[random.randint(-3, 4) for _ in range(2)] for _ in range(2)]
    R = [[sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
    W1 = [[A[i][j] * B[i][j] for j in range(2)] for i in range(2)]
    W2 = [[sum(B[i][k] * A[k][j] for k in range(2)) for j in range(2)] for i in range(2)]
    W3 = [[R[i][j] + (1 if (i + j) % 2 == 0 else -1) for j in range(2)] for i in range(2)]
    b2.add(L, f'إذا كانت A = {mat(A)} و B = {mat(B)} ، فإن {E("A × B")} تساوي:', mat(R), [mat(W1), mat(W2), mat(W3)], 'كل عنصر = مجموع حواصل ضرب عناصر الصف في عناصر العمود المناظرة.')
def t_det(L):
    k = random.choice([2, 2, 3])
    if k == 2:
        a, b_, c, d = [random.randint(-6, 8) for _ in range(4)]; v = a * d - b_ * c
        b2.add(L, f'قيمة المحددة {E(f"∣{n(a)} {n(b_)} ; {n(c)} {n(d)}∣")} :', n(v), [n(a * d + b_ * c), n(b_ * c - a * d) if v else '1', n(a * b_ - c * d) if a * b_ - c * d != v else n(v + 2)], 'ad − bc.')
    else:
        m = [[random.randint(-3, 4) for _ in range(3)] for _ in range(3)]
        v = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1]) - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0]) + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
        b2.add(L, f'قيمة المحددة {E("∣" + " ; ".join(" ".join(n(x) for x in r) for r in m) + "∣")} :', n(v), [n(-v) if v else '1', n(v + 2), n(v - 3)], 'نفك المحددة باستخدام عناصر الصف الأول (أو طريقة الأقطار).')
def t_inv(L):
    a, b_, c = random.randint(1, 6), random.randint(1, 6), random.randint(1, 6)
    if (a * c) % b_ != 0: return
    x = Fr(a * c, b_)
    b2.add(L, f'ما قيمة x التي تجعل المصفوفة {E(f"[{a} {b_} ; x {c}]")} ليس لها نظير ضربي؟', n(x), [n(-x), n(Fr(b_ * c, a)) if Fr(b_ * c, a) != x else n(x + 1), '0'], f'المحددة = 0: {a}×{c} − {b_}x = 0.')
def t_area(L):
    pts = [(random.randint(-3, 4), random.randint(-3, 4)) for _ in range(3)]
    (x1, y1), (x2, y2), (x3, y3) = pts; D = x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2)
    if D == 0: return
    A = Fr(abs(D), 2)
    b2.add(L, f'مساحة المثلث الذي رؤوسه {E("، ".join(f"({n(x)}, {n(y)})" for x, y in pts))} باستخدام المحددات:', n(A), [n(2 * A), n(A + 1), n(A / 2)], 'المساحة = ½ ∣المحددة∣.')
fill(b2, L, M2T[3], [t_order, t_madd, t_mmul, t_det, t_inv, t_area])

L = M2[4]
def cx(a, b_):
    if b_ == 0: return n(a)
    bs = ('' if abs(b_) == 1 else n(abs(b_))) + 'i'
    if a == 0: return ('−' if b_ < 0 else '') + bs
    return f'{n(a)} {"+" if b_ > 0 else "−"} {bs}'
def t_ipow(L):
    k = random.randint(5, 103); v = ['1', 'i', '−1', '−i'][k % 4]
    b2.add(L, f'قيمة {E(f"i{str(k).translate(SUP)}")} :', v, [x for x in ['1', 'i', '−1', '−i'] if x != v], f'{k} ÷ 4 والباقي {k % 4}.')
def t_cop(L):
    a, b_, c, d = [random.choice([x for x in range(-6, 7) if x]) for _ in range(4)]; op = random.choice(['+', '−', '×'])
    if op == '+': r = (a + c, b_ + d); w = [(a + c, b_ - d), (a - c, b_ + d), (a + d, b_ + c)]
    elif op == '−': r = (a - c, b_ - d); w = [(a + c, b_ - d), (a - c, b_ + d), (c - a, d - b_)]
    else: r = (a * c - b_ * d, a * d + b_ * c); w = [(a * c + b_ * d, a * d + b_ * c), (a * c, b_ * d), (a * c - b_ * d, a * d - b_ * c)]
    b2.add(L, f'ناتج {E(f"({cx(a,b_)}) {op} ({cx(c,d)})")} :', E(cx(*r)), [E(cx(*x)) for x in w], 'i² = −1.' if op == '×' else 'نجمع/نطرح الأجزاء الحقيقية والتخيلية كلاً على حدة.')
def t_conj(L):
    a, b_ = random.randint(1, 6), random.choice([x for x in range(-6, 7) if x])
    b2.add(L, f'حاصل ضرب العدد {E(cx(a,b_))} في مرافقه:', str(a * a + b_ * b_), [str(a * a - b_ * b_), E(cx(a * a, b_ * b_)), str(a * a + b_ * b_ + 2)], '(a + bi)(a − bi) = a² + b².')
def t_disc(L):
    a = random.choice([1, 2, 1, 3]); b_ = random.randint(-8, 8); c = random.randint(-8, 8); D = b_ * b_ - 4 * a * c
    v = 'جذران حقيقيان مختلفان' if D > 0 else 'جذر حقيقي واحد (مكرر)' if D == 0 else 'جذران مركبان (تخيليان) مترافقان'
    b2.add(L, f'نوع جذري المعادلة {E(poly([a, b_, c]) + " = 0")} :', v, [x for x in ['جذران حقيقيان مختلفان', 'جذر حقيقي واحد (مكرر)', 'جذران مركبان (تخيليان) مترافقان', 'لا يوجد لها جذور'] if x != v], f'المميز b² − 4ac = {n(D)}.')
def t_croot(L):
    p, q = random.randint(-4, 4), random.randint(1, 5)
    b2.add(L, f'حلا المعادلة {E(poly([1, -2 * p, p * p + q * q]) + " = 0")} :', E(f'{cx(p,q)} ، {cx(p,-q)}'), [E(f'{cx(-p,q)} ، {cx(-p,-q)}') if p else E(f'{cx(1,q)} ، {cx(1,-q)}'), E(f'{n(p+q)} ، {n(p-q)}'), E(f'{cx(q,p)} ، {cx(q,-p)}') if p else E(f'±{q+1}i')], 'باستخدام القانون العام: x = (−b ± √(b² − 4ac)) / 2a.')
def t_sumprod(L):
    r1, r2 = random.randint(-6, 6), random.randint(-6, 6); k = random.choice(['s', 'p'])
    cs = [1, -(r1 + r2), r1 * r2]
    if k == 's': b2.add(L, f'مجموع جذري المعادلة {E(poly(cs) + " = 0")} :', n(r1 + r2), [n(-(r1 + r2)) if r1 + r2 else '1', n(r1 * r2) if r1 * r2 != r1 + r2 else n(r1 + r2 + 2), n(r1 + r2 + 1)], 'مجموع الجذرين = −b/a.')
    else: b2.add(L, f'حاصل ضرب جذري المعادلة {E(poly(cs) + " = 0")} :', n(r1 * r2), [n(-r1 * r2) if r1 * r2 else '1', n(r1 + r2) if r1 + r2 != r1 * r2 else n(r1 * r2 + 2), n(r1 * r2 + 1)], 'حاصل ضرب الجذرين = c/a.')
fill(b2, L, M2T[4], [t_ipow, t_cop, t_conj, t_disc, t_croot, t_sumprod])

L = M2[5]
def t_rem(L):
    cs = [random.choice([1, 2, -1]), random.randint(-4, 4), random.randint(-5, 5), random.randint(-6, 6)]; a = random.randint(-3, 3)
    v = peval(cs, a)
    b2.add(L, f'باقي قسمة {E(poly(cs))} على {E("x " + sg(-a)) if a else E("x")} :', n(v), [n(peval(cs, -a)) if peval(cs, -a) != v else n(v + 2), n(v + 1), n(cs[-1]) if cs[-1] != v else n(v - 3)], f'نظرية الباقي: الباقي = f({n(a)}).')
def t_factor(L):
    r = [random.randint(-4, 4) for _ in range(3)]
    cs = [1, -(r[0] + r[1] + r[2]), r[0] * r[1] + r[0] * r[2] + r[1] * r[2], -r[0] * r[1] * r[2]]
    good = r[random.randrange(3)]; bad = [x for x in range(-5, 6) if x not in r]
    fac = lambda a: E(f'x {sg(-a)}') if a else E('x')
    b2.add(L, f'أي مما يلي عامل من عوامل {E(poly(cs))} ؟', fac(good), [fac(x) for x in random.sample(bad, 3)], f'نظرية العوامل: f({n(good)}) = 0.')
def t_deg(L):
    cs = [random.choice([2, 3, -1, 5, -4]), 0, random.randint(-5, 5), random.randint(-5, 5), random.randint(1, 9)]; cut = random.randint(0, 1); cs = cs[cut:]
    if cs[0] == 0: return
    deg = len(cs) - 1; k = random.choice(['d', 'lc'])
    if k == 'd': b2.add(L, f'درجة كثيرة الحدود {E(poly(cs))} :', str(deg), [str(deg + 1), str(deg - 1), str(len([c for c in cs if c]))] if len([c for c in cs if c]) not in (deg, deg + 1, deg - 1) else [str(deg + 1), str(deg - 1), str(deg + 2)], 'أكبر أس للمتغير.')
    else: b2.add(L, f'المعامل الرئيس لكثيرة الحدود {E(poly(cs))} :', n(cs[0]), [n(cs[-1]) if cs[-1] != cs[0] else '1', str(deg), n(-cs[0])], 'معامل الحد ذي الدرجة الأعلى.')
def t_expand(L):
    a, b_ = random.choice([x for x in range(-6, 7) if x]), random.choice([x for x in range(-6, 7) if x])
    r = [1, a + b_, a * b_]
    b2.add(L, f'ناتج {E(f"(x {sg(a)})(x {sg(b_)})")} :', E(poly(r)), [E(poly([1, a + b_, -a * b_])) if a * b_ else E(poly([1, a + b_, 1])), E(poly([1, a * b_, a + b_])) if a * b_ != a + b_ else E(poly([1, a + b_ + 1, a * b_])), E(poly([1, 0, a * b_])) if a + b_ else E(poly([1, 2, a * b_]))], 'خاصية التوزيع.')
def t_synth(L):
    a = random.randint(-3, 3); q = [1, random.randint(-4, 4), random.randint(-5, 5)]
    cs = [q[0], q[1] - a * q[0], q[2] - a * q[1], -a * q[2]]
    b2.add(L, f'ناتج قسمة {E(poly(cs))} على {E("x " + sg(-a)) if a else E("x")} :', E(poly(q)), [E(poly([1, q[1] + 1, q[2]])), E(poly([1, -q[1], q[2]])) if q[1] else E(poly([1, 1, q[2]])), E(poly([1, q[1], -q[2]])) if q[2] else E(poly([1, q[1], 2]))], 'القسمة التركيبية والباقي صفر.')
def t_nroots(L):
    d = random.randint(2, 7)
    cs = [random.choice([1, 2, -3])] + [random.randint(-5, 5) for _ in range(d - 1)] + [random.randint(1, 9)]
    b2.add(L, f'عدد الجذور (الحقيقية والمركبة مع التكرار) لكثيرة الحدود {E(poly(cs))} :', str(d), [str(d - 1), str(d + 1), str(2 * d)], 'النظرية الأساسية في الجبر: عدد الجذور = الدرجة.')
fill(b2, L, M2T[5], [t_rem, t_factor, t_deg, t_expand, t_synth, t_nroots])

L = M2[6]
def t_fops(L):
    a, b_ = random.randint(1, 4), random.randint(-5, 5); c, d = random.randint(1, 3), random.randint(-4, 4); x = random.randint(-3, 3)
    f_ = lambda t: a * t + b_; g = lambda t: c * t * t + d
    op = random.choice(['+', '−', '×', '∘f', '∘g'])
    if op == '+': v, txt = f_(x) + g(x), f'(f + g)({n(x)})'
    elif op == '−': v, txt = f_(x) - g(x), f'(f − g)({n(x)})'
    elif op == '×': v, txt = f_(x) * g(x), f'(f · g)({n(x)})'
    elif op == '∘f': v, txt = f_(g(x)), f'(f ∘ g)({n(x)})'
    else: v, txt = g(f_(x)), f'(g ∘ f)({n(x)})'
    alt = {f_(x) + g(x), f_(x) - g(x), f_(x) * g(x), f_(g(x)), g(f_(x))} - {v}
    b2.add(L, f'إذا كانت {E(f"f(x) = {poly([a, b_])}")} و {E(f"g(x) = {poly([c, 0, d])}")} ، فإن {E(txt)} تساوي:', n(v), [n(t) for t in sorted(alt)][:3], 'في التركيب نبدأ بالدالة الداخلية.')
def t_finv(L):
    a, b_ = random.choice([2, 3, 4, 5, -2]), random.randint(-6, 6)
    inv = f'(x {sg(-b_)})/{n(a)}' if b_ else f'x/{n(a)}'
    b2.add(L, f'الدالة العكسية للدالة {E(f"f(x) = {poly([a, b_])}")} :', E('f⁻¹(x) = ' + inv), [E('f⁻¹(x) = ' + (f'(x {sg(b_)})/{n(a)}' if b_ else f'{n(a)}x')), E('f⁻¹(x) = ' + poly([Fr(1, a), -b_])), E(f'f⁻¹(x) = 1/({poly([a, b_])})')], 'نبدّل x و y ثم نحل بالنسبة لـ y.')
def t_compexpr(L):
    a, b_, c, d = random.randint(1, 4), random.randint(-5, 5), random.randint(1, 4), random.randint(-5, 5)
    b2.add(L, f'إذا كانت {E(f"f(x) = {poly([a, b_])}")} و {E(f"g(x) = {poly([c, d])}")} ، فإن {E("f(g(x))")} تساوي:', E(poly([a * c, a * d + b_])), [E(poly([a * c, c * b_ + d])) if c * b_ + d != a * d + b_ else E(poly([a * c, a * d + b_ + 1])), E(poly([a + c, b_ + d])) if a + c != a * c else E(poly([a * c + 1, b_ + d])), E(poly([a * c, b_ * d])) if b_ * d != a * d + b_ else E(poly([a * c, b_ * d + 2]))], f'نعوّض g(x) مكان x في f: {n(a)}({poly([c, d])}) {sg(b_)}.')
fill(b2, L, M2T[6], [t_fops, t_finv, t_compexpr])

L = M2[7]
def t_rdom(L):
    a = random.randint(-6, 6); c = random.choice([1, 2, 3])
    b2.add(L, f'مجال الدالة {E(f"f(x) = √({poly([c, -c * a])})")} :', E(f'x ≥ {n(a)}'), [E(f'x ≤ {n(a)}'), E(f'x ≥ {n(-a)}') if a else E('x > 1'), E('ℝ')], 'ما تحت الجذر التربيعي ≥ 0.')
def t_rsolve(L):
    x = random.randint(1, 12); a = random.choice([1, 2, 3]); b_ = random.randint(-3, 10); val = a * x + b_
    r = math.isqrt(val) if val >= 0 else -1
    if r * r != val: return
    b2.add(L, f'حل المعادلة {E(f"√({poly([a, b_])}) = {r}")} :', E(f'x = {n(x)}'), [E(f'x = {n(Fr(r - b_, a))}') if Fr(r - b_, a) != x else E(f'x = {x+1}'), E(f'x = {n(x+2)}'), E(f'x = {n(Fr(r * r + b_, a))}') if Fr(r * r + b_, a) != x else E(f'x = {x-1}')], 'نربّع الطرفين ثم نتحقق من الحل.')
def t_simp(L):
    k = random.choice([8, 12, 18, 20, 27, 32, 45, 48, 50, 72, 75, 98, 200])
    b2.add(L, f'أبسط صورة للمقدار {E(f"√{k}")} :', sqrt_s(k), [sqrt_s(k * 4) if k * 4 != k else '2', f'{k//2}√2', f'√{k//2}' if k % 2 == 0 else f'3√{k}'], 'نخرج أكبر مربع كامل من تحت الجذر.')
def t_exp(L):
    b_, p, q = random.choice([(8, 2, 3), (27, 2, 3), (16, 3, 4), (32, 3, 5), (9, 3, 2), (4, 5, 2), (81, 3, 4), (125, 2, 3)])
    root = round(b_ ** (1 / q)); v = root ** p
    b2.add(L, f'قيمة {E(f"{b_}^({p}/{q})")} :', str(v), [str(root), str(b_ ** p // q) if b_ ** p // q != v else str(v + 1), str(v * root)], f'نأخذ الجذر من الرتبة {q} ثم نرفع للقوة {p}.')
fill(b2, L, M2T[7], [t_rdom, t_rsolve, t_simp, t_exp])

L = M2[8]
def t_undef(L):
    r1, r2 = random.sample(range(-6, 7), 2)
    den = poly([1, -(r1 + r2), r1 * r2])
    b2.add(L, f'قيم x التي تكون عندها الدالة {E(f"f(x) = (x + 7)/({den})")} غير معرفة:', E(f'{n(r1)} ، {n(r2)}'), [E(f'{n(-r1)} ، {n(-r2)}') if (r1 or r2) else E('1 ، 2'), E(f'{n(r1)} فقط'), E(f'{n(r1*r2)}')], 'أصفار المقام.')
def t_hasym(L):
    a, b_ = random.randint(1, 6), random.randint(1, 5); k = random.choice(['eq', 'lt'])
    if k == 'eq': b2.add(L, f'خط التقارب الأفقي للدالة {E(f"f(x) = ({poly([a, 1])})/({poly([b_, -3])})")} :', E(f'y = {n(Fr(a,b_))}'), [E('y = 0'), E(f'x = {n(Fr(3,b_))}'), E(f'y = {n(Fr(b_,a))}') if Fr(b_, a) != Fr(a, b_) else E('y = 1')], 'الدرجتان متساويتان: نسبة المعاملين الرئيسين.')
    else: b2.add(L, f'خط التقارب الأفقي للدالة {E(f"f(x) = {poly([a, 0])}/(x² + {b_})")} :', E('y = 0'), [E(f'y = {a}'), E(f'x = {b_}'), E(f'y = {n(Fr(a,b_))}') if Fr(a, b_) != 0 else E('y = 1')], 'درجة البسط أقل من درجة المقام.')
def t_var(L):
    k = random.choice(['d', 'i']); x1, y1 = random.randint(2, 8), random.randint(2, 12); x2 = random.choice([x for x in range(2, 16) if x != x1])
    if k == 'd': v = Fr(y1 * x2, x1); txt = 'طردياً'
    else: v = Fr(y1 * x1, x2); txt = 'عكسياً'
    b2.add(L, f'إذا كانت y تتغير {txt} مع x ، وكانت y = {y1} عندما x = {x1} ، فما قيمة y عندما x = {x2} ؟', n(v), [n(Fr(y1 * x1, x2)) if k == 'd' else n(Fr(y1 * x2, x1)), n(v + 1), n(Fr(x2, y1))], 'التغير الطردي: y/x ثابت، والعكسي: xy ثابت.')
fill(b2, L, M2T[8], [t_undef, t_hasym, t_var])

L = M2[9]
def t_arith(L):
    a, d, k = random.randint(-10, 15), random.choice([-4, -3, 2, 3, 5, 7]), random.randint(10, 40)
    b2.add(L, f'متتابعة حسابية حدها الأول {n(a)} وأساسها {n(d)} ، ما حدها الـ {k} ؟', n(a + (k - 1) * d), [n(a + k * d), n(a * d ** 0 + (k - 2) * d), n(a + (k - 1) * d + 1)], 'aₙ = a₁ + (n − 1)d.')
def t_asum(L):
    a, d, k = random.randint(1, 10), random.choice([2, 3, 4, 5]), random.choice([10, 12, 15, 20])
    S = k * (2 * a + (k - 1) * d) // 2
    b2.add(L, f'مجموع أول {k} حداً من المتسلسلة الحسابية التي حدها الأول {a} وأساسها {d} :', str(S), [str(S + k), str(k * (a + (k - 1) * d)), str(S - d)], 'Sₙ = n/2 [2a₁ + (n − 1)d].')
def t_geo(L):
    a, r, k = random.choice([1, 2, 3, 5]), random.choice([2, 3, -2]), random.randint(4, 7)
    b2.add(L, f'متتابعة هندسية حدها الأول {a} وأساسها {n(r)} ، ما حدها الـ {k} ؟', n(a * r ** (k - 1)), [n(a * r ** k), n(a * r * (k - 1)), n(-a * r ** (k - 1))], 'aₙ = a₁ r^(n − 1).')
def t_gsum(L):
    a, r, k = random.choice([1, 2, 3]), random.choice([2, 3]), random.randint(4, 6)
    S = a * (r ** k - 1) // (r - 1)
    b2.add(L, f'مجموع أول {k} حدود من المتسلسلة الهندسية التي حدها الأول {a} وأساسها {r} :', str(S), [str(a * r ** k), str(a * r ** (k - 1)), str(S + a)], 'Sₙ = a₁(rⁿ − 1)/(r − 1).')
def t_inf(L):
    a = random.choice([2, 3, 4, 6, 8, 10, 12]); r = random.choice([Fr(1, 2), Fr(1, 3), Fr(1, 4), Fr(2, 3), Fr(-1, 2), Fr(3, 4)])
    S = a / (1 - r)
    b2.add(L, f'مجموع المتسلسلة الهندسية اللانهائية التي حدها الأول {a} وأساسها {n(r)} :', n(S), [n(a / (1 + r)), n(a * r), n(S + 1)], 'S = a₁/(1 − r) حيث ∣r∣ < 1.')
def t_sigma(L):
    a, b_, k = random.randint(1, 5), random.randint(-3, 4), random.randint(4, 8)
    S = sum(a * i + b_ for i in range(1, k + 1))
    b2.add(L, f'قيمة {E(f"Σ ({poly([a, b_], 'i')})")} حيث i من 1 إلى {k} :', str(S), [str(S + a), str(a * k + b_), str(S - b_ * k + 1) if S - b_ * k + 1 != S else str(S + 2)], 'نجمع الحدود أو نستخدم قانون مجموع المتسلسلة الحسابية.')
fill(b2, L, M2T[9], [t_arith, t_asum, t_geo, t_gsum, t_inf, t_sigma])

L = M2[10]
def t_bterms(L):
    k = random.randint(4, 15)
    b2.add(L, f'عدد حدود مفكوك {E(f"(a + b){str(k).translate(SUP)}")} :', str(k + 1), [str(k), str(k + 2), str(2 * k)], 'عدد الحدود = n + 1.')
def t_bcoef(L):
    k = random.randint(4, 8); r = random.randint(1, k - 1)
    b2.add(L, f'معامل الحد الذي يحتوي {E(f"x{str(k-r).translate(SUP)}y{str(r).translate(SUP)}")} في مفكوك {E(f"(x + y){str(k).translate(SUP)}")} :', str(math.comb(k, r)), [str(math.comb(k, r) + k), str(k * r), str(math.comb(k, r - 1)) if math.comb(k, r - 1) != math.comb(k, r) else str(math.comb(k, r) * 2)], f'C({k}, {r}).')
def t_bterm2(L):
    k = random.choice([4, 5, 6]); a = random.choice([2, 3]); r = random.randint(1, k - 1)
    c = math.comb(k, r) * a ** (k - r)
    b2.add(L, f'معامل {E(f"x{str(k-r).translate(SUP) if k-r>1 else ''}")} في مفكوك {E(f"({a}x + 1){str(k).translate(SUP)}")} :', str(c), [str(math.comb(k, r)), str(c * a), str(math.comb(k, r) * a)], f'C({k}, {r}) × {a}^{k-r}.')
fill(b2, L, M2T[10], [t_bterms, t_bcoef, t_bterm2])

L = M2[11]
def t_perm(L):
    nn, r = random.randint(4, 9), random.randint(2, 4); k = random.choice(['P', 'C'])
    if k == 'P': b2.add(L, f'قيمة {E(f"{nn}P{r}")} (عدد التباديل):', str(math.perm(nn, r)), [str(math.comb(nn, r)), str(nn ** r), str(math.perm(nn, r - 1))], 'nPr = n!/(n − r)!.')
    else: b2.add(L, f'بكم طريقة يمكن اختيار {r} طلاب من بين {nn} طلاب (دون ترتيب)؟', str(math.comb(nn, r)), [str(math.perm(nn, r)), str(nn * r), str(math.comb(nn, r) + nn)], 'التوافيق: C(n, r) = n!/[r!(n − r)!].')
def t_dice(L):
    s = random.randint(3, 11); ways = sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == s)
    b2.add(L, f'أُلقي مكعبا أرقام، ما احتمال أن يكون مجموع العددين الظاهرين {s} ؟', n(Fr(ways, 36)), [n(Fr(ways + 1, 36)), n(Fr(1, 6)) if Fr(ways, 36) != Fr(1, 6) else n(Fr(1, 12)), n(Fr(ways, 12))], f'عدد الحالات المواتية {ways} من 36.')
def t_indep(L):
    p, q = random.choice([Fr(1, 2), Fr(1, 3), Fr(2, 5), Fr(3, 4)]), random.choice([Fr(1, 4), Fr(1, 2), Fr(2, 3), Fr(1, 5)]); k = random.choice(['and', 'or', 'not'])
    if k == 'and': b2.add(L, f'حادثتان مستقلتان A و B ، فيهما P(A) = {n(p)} و P(B) = {n(q)} ، ما P(A ∩ B) ؟', n(p * q), [n(p + q) if p + q <= 1 else n(p + q - 1 + Fr(1, 10)), n(p + q - p * q), n(p / q) if p / q <= 1 else n(q / p)], 'P(A ∩ B) = P(A) × P(B).')
    elif k == 'or': b2.add(L, f'حادثتان مستقلتان A و B ، فيهما P(A) = {n(p)} و P(B) = {n(q)} ، ما P(A ∪ B) ؟', n(p + q - p * q), [n(p * q), n(min(p + q, Fr(1))) if p + q - p * q != min(p + q, 1) else n(Fr(1, 2)), n(1 - p * q)], 'P(A ∪ B) = P(A) + P(B) − P(A ∩ B).')
    else: b2.add(L, f'إذا كان احتمال وقوع حادثة {n(p)} ، فما احتمال عدم وقوعها؟', n(1 - p), [n(p) if p != 1 - p else n(Fr(1, 4)), '1', '0'], 'P(A′) = 1 − P(A).')
def t_circ(L):
    nn = random.randint(4, 8)
    b2.add(L, f'بكم طريقة يمكن أن يجلس {nn} أشخاص حول طاولة دائرية؟', str(math.factorial(nn - 1)), [str(math.factorial(nn)), str(math.factorial(nn - 2)), str(nn * (nn - 1))], '(n − 1)! للتباديل الدائرية.')
def t_word(L):
    w, cnt = random.choice([('BOOK', 12), ('LEVEL', 30), ('APPLE', 60), ('MAMA', 6), ('SAUDI', 120), ('ANNA', 6)])
    b2.add(L, f'كم ترتيباً مختلفاً لأحرف الكلمة {E(w)} ؟', str(cnt), [str(math.factorial(len(w))), str(cnt // 2) if cnt % 2 == 0 else str(cnt + 1), str(cnt * 2)], 'n! مقسوماً على مضروب تكرار كل حرف مكرر.')
fill(b2, L, M2T[11], [t_perm, t_dice, t_indep, t_circ, t_word])

L = M2[12]
EX = {0: ('0', '1', '0'), 30: ('½', '√3/2', '√3/3'), 45: ('√2/2', '√2/2', '1'), 60: ('√3/2', '½', '√3'), 90: ('1', '0', 'غير معرف')}
def neg(s): return s if s in ('0', 'غير معرف') else ('−' + s)
def t_exact(L):
    ref = random.choice([30, 45, 60]); q = random.choice([1, 2, 3, 4]); ang = {1: ref, 2: 180 - ref, 3: 180 + ref, 4: 360 - ref}[q]; fn = random.choice(['sin', 'cos', 'tan'])
    i = ['sin', 'cos', 'tan'].index(fn); v = EX[ref][i]
    pos = {1: ('sin', 'cos', 'tan'), 2: ('sin',), 3: ('tan',), 4: ('cos',)}[q]
    val = v if fn in pos else neg(v)
    alts = list(dict.fromkeys([neg(v) if val == v else v, EX[ref][(i + 1) % 2] if i < 2 else '√3/3', neg(EX[ref][(i + 1) % 2]) if i < 2 else '−√3', '½', '−½', '1']))
    b2.add(L, f'القيمة الدقيقة لـ {E(f"{fn} {ang}°")} :', val, [a for a in alts if a != val][:3], f'الزاوية المرجعية {ref}° ، والإشارة حسب الربع {["الأول","الثاني","الثالث","الرابع"][q-1]}.')
def t_rad(L):
    d = random.choice([30, 45, 60, 90, 120, 135, 150, 180, 210, 225, 240, 270, 300, 315, 330, 360]); fr_ = Fr(d, 180); k = random.choice([0, 1])
    rs = (('' if fr_.numerator == 1 else str(fr_.numerator)) + 'π' + ('' if fr_.denominator == 1 else f'/{fr_.denominator}'))
    if k == 0: b2.add(L, f'الزاوية {d}° بالراديان:', rs, [(('' if (fr_ * 2).numerator == 1 else str((fr_ * 2).numerator)) + 'π' + ('' if (fr_ * 2).denominator == 1 else f'/{(fr_*2).denominator}')), f'{d}π', 'π/' + str(d // 15)], 'نضرب في π/180.')
    else: b2.add(L, f'الزاوية {rs} راديان بالدرجات:', f'{d}°', [f'{d*2}°', f'{d//2}°', f'{360-d}°' if 360 - d != d else '90°'], 'نضرب في 180/π.')
def t_ref(L):
    a = random.choice([110, 135, 150, 200, 225, 240, 300, 315, 330, 400, 480, 120, 160, 250]); r = a % 360
    ref = r if r <= 90 else 180 - r if r <= 180 else r - 180 if r <= 270 else 360 - r
    b2.add(L, f'الزاوية المرجعية للزاوية {a}° :', f'{ref}°', [f'{180-ref}°', f'{r}°' if r != ref else f'{ref+10}°', f'{90-ref}°' if 90 - ref not in (ref, 180 - ref) else '15°'], 'الزاوية الحادة بين ضلع الانتهاء والمحور x.')
def t_tarea(L):
    a, b_ = random.randint(4, 14), random.randint(4, 14); C = random.choice([30, 90, 150])
    A = Fr(a * b_, 2) * (Fr(1, 2) if C != 90 else 1)
    b2.add(L, f'مساحة المثلث ABC الذي فيه a = {a} و b = {b_} و m∠C = {C}° :', n(A), [n(A * 2), n(Fr(a * b_)), n(A + 1)], '½ ab sin C.')
def t_right(L):
    h = random.choice([6, 8, 10, 12, 14, 20]); ang = random.choice([30, 60]); k = random.choice(['opp', 'adj'])
    v = Fr(h, 2) if (ang == 30 and k == 'opp') or (ang == 60 and k == 'adj') else None
    if v is None:
        r = f'{n(Fr(h,2))}√3'
        b2.add(L, f'مثلث قائم الزاوية طول وتره {h} ، ما طول الضلع {"المقابل" if k=="opp" else "المجاور"} للزاوية {ang}° ؟', r, [n(Fr(h, 2)), f'{h}√3', f'{n(Fr(h,2))}√2'], f'{"sin" if k=="opp" else "cos"} {ang}° = √3/2.')
    else: b2.add(L, f'مثلث قائم الزاوية طول وتره {h} ، ما طول الضلع {"المقابل" if k=="opp" else "المجاور"} للزاوية {ang}° ؟', n(v), [f'{n(Fr(h,2))}√3', str(h), f'{n(Fr(h,2))}√2'], f'{"sin" if k=="opp" else "cos"} {ang}° = ½.')
fill(b2, L, M2T[12], [t_exact, t_rad, t_ref, t_tarea, t_right])

# ================================================================= رياضيات 3
M3 = ['تحليل الدوال', 'الدوال الأسية واللوغاريتمية', 'المتطابقات المثلثية', 'القطوع المخروطية', 'المتجهات', 'الإحداثيات القطبية', 'الإحصاء', 'النهايات', 'الاشتقاق والتكامل']
M3T = [30, 35, 30, 25, 30, 20, 25, 25, 30]
b3 = Bank()

L = M3[0]
concept(b3, L, [
 ('الدالة الزوجية تكون متماثلة حول:', 'المحور y', ['نقطة الأصل', 'المحور x', 'المستقيم y = x'], 'f(−x) = f(x).'),
 ('الدالة الفردية تكون متماثلة حول:', 'نقطة الأصل', ['المحور y', 'المحور x', 'المستقيم y = x'], 'f(−x) = −f(x).'),
 ('التمثيل البياني لـ f(x − 3) هو تمثيل f(x) مزاحاً:', '3 وحدات إلى اليمين', ['3 وحدات إلى اليسار', '3 وحدات إلى الأعلى', '3 وحدات إلى الأسفل'], 'الإزاحة الأفقية عكس الإشارة.'),
 ('التمثيل البياني لـ f(x) + 2 هو تمثيل f(x) مزاحاً:', 'وحدتين إلى الأعلى', ['وحدتين إلى الأسفل', 'وحدتين إلى اليمين', 'وحدتين إلى اليسار'], 'إزاحة رأسية.'),
 ('التمثيل البياني لـ −f(x) هو انعكاس لتمثيل f(x) حول:', 'المحور x', ['المحور y', 'نقطة الأصل', 'المستقيم y = x'], 'تتغير إشارة y.'),
])
def t_parity(L):
    k = random.choice(['e', 'o', 'n']); a = random.randint(1, 4); b_ = random.randint(1, 5)
    ex = {'e': poly([a, 0, b_, 0, 0])[:0] + poly([a, 0, b_]).replace('x', 'x²', 0), 'o': poly([a, 0, b_, 0]), 'n': poly([a, b_, 1])}
    ex['e'] = poly([a, 0, 0, 0, b_]) if random.random() < 0.5 else poly([a, 0, -b_])
    v = {'e': 'زوجية', 'o': 'فردية', 'n': 'ليست زوجية ولا فردية'}[k]
    b3.add(L, f'الدالة {E("f(x) = " + ex[k])} :', v, [x for x in ['زوجية', 'فردية', 'ليست زوجية ولا فردية', 'زوجية وفردية معاً'] if x != v], 'نحسب f(−x) ونقارنها بـ f(x) و −f(x).')
def t_aroc(L):
    cs = [random.choice([1, 2, -1]), random.randint(-4, 4), random.randint(-5, 5)]; a, b_ = sorted(random.sample(range(-3, 5), 2))
    v = Fr(peval(cs, b_) - peval(cs, a), b_ - a)
    b3.add(L, f'متوسط معدل التغير للدالة {E("f(x) = " + poly(cs))} في الفترة {E(f"[{n(a)}, {n(b_)}]")} :', n(v), [n(-v) if v else '1', n(peval(cs, b_) - peval(cs, a)), n(v + 1)], '(f(b) − f(a))/(b − a).')
def t_vertex(L):
    h, k_ = random.randint(-4, 4), random.randint(-6, 6); a = random.choice([1, -1, 2, -2])
    cs = [a, -2 * a * h, a * h * h + k_]
    t = 'صغرى' if a > 0 else 'عظمى'
    b3.add(L, f'للدالة {E("f(x) = " + poly(cs))} قيمة {t} تساوي:', n(k_), [n(-k_) if k_ else '1', n(h), n(cs[2])] if cs[2] != k_ else [n(-k_) if k_ else '1', n(h) if h != k_ else n(h + 2), n(k_ + 3)], f'الرأس عند x = −b/2a = {n(h)} ، فالقيمة f({n(h)}) = {n(k_)}.', svg_plot(lambda x: peval(cs, x), -6, 6, min(-8, k_ - 2), max(8, k_ + 2)))
def t_zeros(L):
    r1, r2 = random.sample(range(-5, 6), 2)
    cs = [1, -(r1 + r2), r1 * r2]
    b3.add(L, f'أصفار الدالة {E("f(x) = " + poly(cs))} :', E(f'{n(min(r1,r2))} ، {n(max(r1,r2))}'), [E(f'{n(-max(r1,r2))} ، {n(-min(r1,r2))}') if (r1 + r2) else E(f'{n(r1*r2)} ، 1'), E(f'{n(r1+r2)} ، {n(r1*r2)}'), E(f'{n(min(r1,r2)-1)} ، {n(max(r1,r2)+1)}')], 'نحلل إلى عوامل ونساوي كل عامل بالصفر.')
def t_end(L):
    lc = random.choice([1, -1, 2, -3]); d = random.randint(2, 6)
    up = lc > 0
    if d % 2 == 0: v = 'f(x) → ∞ عندما x → ±∞' if up else 'f(x) → −∞ عندما x → ±∞'
    else: v = 'f(x) → ∞ عندما x → ∞ ، و f(x) → −∞ عندما x → −∞' if up else 'f(x) → −∞ عندما x → ∞ ، و f(x) → ∞ عندما x → −∞'
    allv = ['f(x) → ∞ عندما x → ±∞', 'f(x) → −∞ عندما x → ±∞', 'f(x) → ∞ عندما x → ∞ ، و f(x) → −∞ عندما x → −∞', 'f(x) → −∞ عندما x → ∞ ، و f(x) → ∞ عندما x → −∞']
    cs = [lc] + [random.randint(-3, 3) for _ in range(d)]
    b3.add(L, f'سلوك طرفي التمثيل البياني للدالة {E("f(x) = " + poly(cs))} :', E(v), [E(x) for x in allv if x != v], 'يحدده المعامل الرئيس ودرجة كثيرة الحدود.')
fill(b3, L, M3T[0], [t_parity, t_aroc, t_vertex, t_zeros, t_end])

L = M3[1]
concept(b3, L, [
 ('الصورة اللوغاريتمية للمعادلة bˣ = y هي:', 'log_b y = x', ['log_x y = b', 'log_b x = y', 'log_y b = x'], 'تعريف اللوغاريتم.'),
 ('اللوغاريتم الطبيعي ln x أساسه:', 'e', ['10', '2', '1'], 'e ≈ 2.718.'),
 ('log_b 1 يساوي:', '0', ['1', 'b', 'غير معرف'], 'b⁰ = 1.'),
 ('مجال الدالة f(x) = log x :', 'x > 0', ['x ≥ 0', 'ℝ', 'x < 0'], 'اللوغاريتم معرف للأعداد الموجبة فقط.'),
 ('الدالة f(x) = aˣ حيث 0 < a < 1 تمثل:', 'اضمحلالاً أسياً', ['نمواً أسياً', 'دالة خطية', 'دالة ثابتة'], 'تتناقص كلما زادت x.'),
 ('خط التقارب الأفقي للدالة f(x) = 2ˣ :', 'y = 0', ['x = 0', 'y = 1', 'y = 2'], 'تقترب من الصفر عندما x → −∞.'),
])
def t_log(L):
    b_, e = random.choice([(2, 3), (2, 5), (3, 2), (3, 4), (5, 2), (5, 3), (10, 3), (4, 3), (2, 6), (7, 2), (10, 4)]); k = random.choice(['pos', 'neg'])
    if k == 'pos': b3.add(L, f'قيمة {E(f"log_{b_} {b_**e}")} :', str(e), [str(e + 1), str(b_ ** e // b_), str(e - 1)], f'{b_}^{e} = {b_**e}.')
    else: b3.add(L, f'قيمة {E(f"log_{b_} (1/{b_**e})")} :', f'−{e}', [str(e), f'1/{e}', f'−{e+1}'], f'1/{b_**e} = {b_}^(−{e}).')
def t_expeq(L):
    b_, x = random.choice([2, 3, 5, 4]), random.randint(1, 5); a = random.randint(1, 3); c = random.randint(-3, 3)
    rhs = a * x + c
    if rhs < 1 or rhs > 7: return
    b3.add(L, f'حل المعادلة {E(f"{b_}^({poly([a, c])}) = {b_**rhs}")} :', E(f'x = {n(x)}'), [E(f'x = {n(x+1)}'), E(f'x = {n(rhs)}') if rhs != x else E(f'x = {n(x-1)}'), E(f'x = {n(Fr(b_**rhs - c, a))}') if Fr(b_ ** rhs - c, a) != x else E(f'x = {x+2}')], f'نوحّد الأساسات: {poly([a, c])} = {rhs}.')
def t_logprop(L):
    k = random.choice(['add', 'sub', 'pow']); b_ = random.choice([2, 3, 10])
    if k == 'add':
        p, q = random.choice([(4, 8), (2, 16), (8, 4), (3, 9), (10, 100), (25, 5)])
        if b_ ** round(math.log(p * q, b_)) != p * q: b_ = {32: 2, 27: 3, 1000: 10, 125: 5}.get(p * q, 2)
        v = round(math.log(p * q, b_))
        if b_ ** v != p * q: return
        b3.add(L, f'قيمة {E(f"log_{b_} {p} + log_{b_} {q}")} :', str(v), [str(v + 1), f'log_{b_} {p+q}', str(v - 1)], 'log a + log b = log(ab).')
    elif k == 'sub':
        p, q = random.choice([(32, 4), (81, 3), (1000, 10), (64, 2), (243, 9)]); b_ = {32: 2, 81: 3, 1000: 10, 64: 2, 243: 3}[p]
        v = round(math.log(p / q, b_))
        b3.add(L, f'قيمة {E(f"log_{b_} {p} − log_{b_} {q}")} :', str(v), [str(v + 1), f'log_{b_} {p-q}', str(v - 1)], 'log a − log b = log(a/b).')
    else:
        a, e = random.choice([(2, 3), (3, 2), (5, 2), (10, 3)]); m = random.randint(2, 5)
        b3.add(L, f'قيمة {E(f"log_{a} ({a**e})^{m}")} :', str(e * m), [str(e + m), str(e), str(m)], 'log aⁿ = n log a.')
def t_lneq(L):
    k = random.choice(['ln', 'log']); x = random.randint(2, 9)
    if k == 'ln': b3.add(L, f'قيمة {E(f"ln e^{x}")} :', str(x), [f'e^{x}', '1', str(x + 1)], 'ln و e دالتان عكسيتان.')
    else:
        a = random.randint(1, 4); c = random.randint(-5, 5); rhs = random.choice([1, 2]); val = 10 ** rhs
        xx = Fr(val - c, a)
        b3.add(L, f'حل المعادلة {E(f"log ({poly([a, c])}) = {rhs}")} :', E(f'x = {n(xx)}'), [E(f'x = {n(Fr(rhs - c, a))}'), E(f'x = {n(xx + 1)}'), E(f'x = {n(Fr(val + c, a))}') if c else E(f'x = {n(xx*2)}')], f'{poly([a, c])} = 10^{rhs}.')
def t_growth(L):
    P = random.choice([1000, 2000, 5000]); r = random.choice([0.05, 0.1, 0.2]); t = random.choice([2, 3])
    A = P * (1 + r) ** t
    b3.add(L, f'مبلغ {P} ريال يُستثمر بفائدة مركبة سنوية {f(r*100)}% ، ما جملة المبلغ بعد {t} سنوات؟ (بالتقريب لأقرب ريال)', f'{round(A)} ريال', [f'{round(P*(1+r*t))} ريال', f'{round(P*r*t)} ريال', f'{round(P*(1+r)**(t+1))} ريال'], f'A = P(1 + r)^t = {P}({f(1+r)})^{t}.')
fill(b3, L, M3T[1], [t_log, t_expeq, t_logprop, t_lneq, t_growth])

L = M3[2]
concept(b3, L, [
 ('المتطابقة الأساسية:', 'sin²θ + cos²θ = 1', ['sin²θ − cos²θ = 1', 'sinθ + cosθ = 1', 'tan²θ + 1 = cot²θ'], 'متطابقة فيثاغورس.'),
 ('1 + tan²θ يساوي:', 'sec²θ', ['csc²θ', 'cos²θ', 'cot²θ'], 'متطابقة فيثاغورس.'),
 ('1 + cot²θ يساوي:', 'csc²θ', ['sec²θ', 'sin²θ', 'tan²θ'], 'متطابقة فيثاغورس.'),
 ('sin 2θ يساوي:', '2 sinθ cosθ', ['2 sinθ', 'sin²θ − cos²θ', 'cos²θ − sin²θ'], 'متطابقة ضعف الزاوية.'),
 ('cos 2θ يساوي:', 'cos²θ − sin²θ', ['2 sinθ cosθ', 'sin²θ − cos²θ', '2 cosθ'], 'وتساوي أيضاً 1 − 2sin²θ أو 2cos²θ − 1.'),
 ('sin(A + B) يساوي:', 'sinA cosB + cosA sinB', ['sinA cosB − cosA sinB', 'cosA cosB − sinA sinB', 'sinA + sinB'], 'متطابقة مجموع زاويتين.'),
 ('cos(A − B) يساوي:', 'cosA cosB + sinA sinB', ['cosA cosB − sinA sinB', 'sinA cosB − cosA sinB', 'cosA − cosB'], 'متطابقة الفرق.'),
 ('sin(−θ) يساوي:', '−sinθ', ['sinθ', 'cosθ', '−cosθ'], 'الجيب دالة فردية.'),
 ('cos(−θ) يساوي:', 'cosθ', ['−cosθ', 'sinθ', '−sinθ'], 'جيب التمام دالة زوجية.'),
])
def t_pyth3(L):
    a, b_, c = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)]); q = random.choice([1, 2, 3, 4]); fn = random.choice(['cos', 'tan'])
    s = Fr(a, c) * (1 if q in (1, 2) else -1); co = Fr(b_, c) * (1 if q in (1, 4) else -1)
    v = co if fn == 'cos' else s / co
    qn = ['الأول', 'الثاني', 'الثالث', 'الرابع'][q - 1]
    b3.add(L, f'إذا كان {E(f"sinθ = {n(s)}")} وكانت θ في الربع {qn} ، فما قيمة {fn}θ ؟', n(v), [n(-v), n(Fr(c, b_)) if fn == 'cos' else n(Fr(b_, a)), n(Fr(a, b_)) if fn == 'cos' else n(Fr(a, c))], 'sin²θ + cos²θ = 1 ، والإشارة حسب الربع.')
def t_sum(L):
    d = {75: ('sin', '(√6 + √2)/4'), 15: ('sin', '(√6 − √2)/4')}
    a = random.choice([(75, 'sin', '(√6 + √2)/4'), (15, 'sin', '(√6 − √2)/4'), (75, 'cos', '(√6 − √2)/4'), (15, 'cos', '(√6 + √2)/4'), (105, 'sin', '(√6 + √2)/4'), (105, 'cos', '(√2 − √6)/4')])
    ang, fn, v = a
    opts = ['(√6 + √2)/4', '(√6 − √2)/4', '(√2 − √6)/4', '(√3 + 1)/2']
    b3.add(L, f'القيمة الدقيقة لـ {E(f"{fn} {ang}°")} :', E(v), [E(o) for o in opts if o != v][:3], f'نكتب {ang}° كمجموع أو فرق زاويتين خاصتين (مثل 45° و 30°).')
def t_double(L):
    a, b_, c = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17)]); k = random.choice(['s', 'c'])
    s, co = Fr(a, c), Fr(b_, c)
    if k == 's': b3.add(L, f'إذا كان {E(f"sinθ = {n(s)}")} و {E(f"cosθ = {n(co)}")} ، فإن sin 2θ تساوي:', n(2 * s * co), [n(2 * s), n(s * co), n(co * co - s * s)], 'sin 2θ = 2 sinθ cosθ.')
    else: b3.add(L, f'إذا كان {E(f"sinθ = {n(s)}")} و {E(f"cosθ = {n(co)}")} ، فإن cos 2θ تساوي:', n(co * co - s * s), [n(2 * s * co), n(s * s - co * co), n(2 * co)], 'cos 2θ = cos²θ − sin²θ.')
def t_solve(L):
    eqs = [('sin x = ½', 'π/6 ، 5π/6'), ('cos x = ½', 'π/3 ، 5π/3'), ('tan x = 1', 'π/4 ، 5π/4'), ('sin x = −1', '3π/2'), ('cos x = 0', 'π/2 ، 3π/2'), ('sin x = √3/2', 'π/3 ، 2π/3'), ('cos x = −1', 'π'), ('2 sin x − 1 = 0', 'π/6 ، 5π/6')]
    e, v = random.choice(eqs)
    b3.add(L, f'حلول المعادلة {E(e)} في الفترة {E("[0, 2π)")} :', E(v), [E(x[1]) for x in random.sample([x for x in eqs if x[1] != v], 3)], 'نستعمل دائرة الوحدة والقيم الخاصة.')
def t_simpl(L):
    d = [('sinθ cotθ', 'cosθ'), ('cosθ tanθ', 'sinθ'), ('(1 − cos²θ)/sinθ', 'sinθ'), ('sec²θ − tan²θ', '1'), ('sinθ secθ', 'tanθ'), ('cscθ sinθ', '1'), ('(1 − sin²θ) sec²θ', '1'), ('tanθ cosθ cscθ', '1')]
    e, v = random.choice(d)
    b3.add(L, f'أبسط صورة للعبارة {E(e)} :', v, [x for x in ['sinθ', 'cosθ', 'tanθ', '1', 'secθ', 'cotθ'] if x != v][:3], 'نكتب الدوال بدلالة sin و cos ثم نبسّط.')
fill(b3, L, M3T[2], [t_pyth3, t_sum, t_double, t_solve, t_simpl])

L = M3[3]
concept(b3, L, [
 ('مجموعة النقاط في المستوى التي يكون مجموع بعديها عن نقطتين ثابتتين ثابتاً تسمى:', 'القطع الناقص', ['القطع الزائد', 'القطع المكافئ', 'الدائرة'], 'النقطتان هما البؤرتان.'),
 ('مجموعة النقاط التي يكون الفرق المطلق بين بعديها عن نقطتين ثابتتين ثابتاً:', 'القطع الزائد', ['القطع الناقص', 'القطع المكافئ', 'الدائرة'], 'له خطا تقارب.'),
 ('مجموعة النقاط التي تبعد البعد نفسه عن نقطة ثابتة ومستقيم ثابت:', 'القطع المكافئ', ['القطع الناقص', 'القطع الزائد', 'الدائرة'], 'النقطة البؤرة والمستقيم الدليل.'),
 ('الاختلاف المركزي للقطع الناقص يكون:', 'بين 0 و 1', ['أكبر من 1', 'يساوي 1', 'سالباً'], 'e = c/a.'),
 ('الاختلاف المركزي للقطع الزائد يكون:', 'أكبر من 1', ['بين 0 و 1', 'يساوي 0', 'يساوي 1'], 'لأن c > a.'),
])
def t_parab(L):
    p = random.choice([1, 2, 3, -1, -2, 4]); k = random.choice(['f', 'd'])
    eq = f'y² = {n(4*p)}x'
    if k == 'f': b3.add(L, f'بؤرة القطع المكافئ {E(eq)} :', E(f'({n(p)}, 0)'), [E(f'(0, {n(p)})'), E(f'({n(4*p)}, 0)'), E(f'({n(-p)}, 0)')], f'y² = 4px ← p = {n(p)}.')
    else: b3.add(L, f'معادلة دليل القطع المكافئ {E(eq)} :', E(f'x = {n(-p)}'), [E(f'x = {n(p)}'), E(f'y = {n(-p)}'), E(f'x = {n(-4*p)}')], f'الدليل x = −p ، p = {n(p)}.')
def t_ellipse(L):
    a, b_, c = random.choice([(5, 4, 3), (5, 3, 4), (13, 12, 5), (10, 8, 6), (17, 15, 8)]); k = random.choice(['f', 'maj', 'e'])
    eq = f'x²/{a*a} + y²/{b_*b_} = 1'
    if k == 'f': b3.add(L, f'بؤرتا القطع الناقص {E(eq)} :', E(f'(±{c}, 0)'), [E(f'(0, ±{c})'), E(f'(±{a}, 0)'), E(f'(±{b_}, 0)')], f'c² = a² − b² = {a*a} − {b_*b_}.')
    elif k == 'maj': b3.add(L, f'طول المحور الأكبر للقطع الناقص {E(eq)} :', str(2 * a), [str(a), str(2 * b_), str(a * a)], 'طول المحور الأكبر = 2a.')
    else: b3.add(L, f'الاختلاف المركزي للقطع الناقص {E(eq)} :', n(Fr(c, a)), [n(Fr(a, c)), n(Fr(b_, a)), n(Fr(c, b_))], 'e = c/a.')
def t_hyper(L):
    a, b_ = random.choice([(3, 4), (4, 3), (5, 12), (2, 3), (6, 8)]); c2 = a * a + b_ * b_; k = random.choice(['as', 'f'])
    eq = f'x²/{a*a} − y²/{b_*b_} = 1'
    if k == 'as': b3.add(L, f'معادلتا خطي التقارب للقطع الزائد {E(eq)} :', E(f'y = ±{n(Fr(b_,a))}x'), [E(f'y = ±{n(Fr(a,b_))}x'), E(f'y = ±{b_}x'), E(f'x = ±{a}')], 'y = ±(b/a)x.')
    else: b3.add(L, f'بؤرتا القطع الزائد {E(eq)} :', E(f'(±{sqrt_s(c2)}, 0)'), [E(f'(0, ±{sqrt_s(c2)})'), E(f'(±{a}, 0)'), E(f'(±{sqrt_s(abs(a*a-b_*b_))}, 0)') if a != b_ else E('(±1, 0)')], f'c² = a² + b² = {c2}.')
def t_classify(L):
    d = [('4x² + 9y² = 36', 'قطع ناقص'), ('x² + y² = 25', 'دائرة'), ('y² = 8x', 'قطع مكافئ'), ('x² − y² = 9', 'قطع زائد'), ('3x² + 3y² − 6x = 12', 'دائرة'), ('x² − 4y² = 16', 'قطع زائد'), ('x² = −12y', 'قطع مكافئ'), ('2x² + y² = 8', 'قطع ناقص')]
    e, v = random.choice(d)
    b3.add(L, f'نوع القطع المخروطي الذي معادلته {E(e)} :', v, [x for x in ['دائرة', 'قطع ناقص', 'قطع زائد', 'قطع مكافئ'] if x != v], 'نقارن معاملي x² و y² وإشارتيهما.')
fill(b3, L, M3T[3], [t_parab, t_ellipse, t_hyper, t_classify])

L = M3[4]
concept(b3, L, [
 ('الكمية المتجهة لها:', 'مقدار واتجاه', ['مقدار فقط', 'اتجاه فقط', 'لا مقدار ولا اتجاه'], 'مثل السرعة المتجهة والقوة.'),
 ('يكون المتجهان متعامدين إذا كان حاصل ضربهما الداخلي:', 'صفراً', ['1', '−1', 'أكبر من صفر'], 'u · v = ∣u∣∣v∣cosθ.'),
 ('متجه الوحدة هو متجه طوله:', '1', ['0', '2', 'غير محدد'], 'u/∣u∣.'),
 ('حاصل الضرب الاتجاهي لمتجهين في الفضاء يكون:', 'متجهاً عمودياً على كل منهما', ['عدداً حقيقياً', 'موازياً لأحدهما', 'صفراً دائماً'], 'u × v.'),
])
def vec(*c): return E('⟨' + ', '.join(n(x) for x in c) + '⟩')
def t_mag(L):
    a, b_ = random.choice([(3, 4), (5, 12), (6, 8), (1, 1), (2, 3), (8, 15), (-3, 4), (5, -12)]); k = random.choice([2, 3])
    if k == 2: b3.add(L, f'طول المتجه {vec(a, b_)} :', sqrt_s(a * a + b_ * b_), [str(abs(a) + abs(b_)), sqrt_s(a * a + b_ * b_ + 1), str(a * a + b_ * b_)], '∣v∣ = √(a² + b²).')
    else:
        c = random.choice([2, 4, 12]); s = a * a + b_ * b_ + c * c
        b3.add(L, f'طول المتجه {vec(a, b_, c)} :', sqrt_s(s), [str(abs(a) + abs(b_) + c), sqrt_s(s + 1), str(s)], '∣v∣ = √(a² + b² + c²).')
def t_vadd(L):
    u = (random.randint(-5, 5), random.randint(-5, 5)); v = (random.randint(-5, 5), random.randint(-5, 5)); k = random.choice([2, 3])
    r = (k * u[0] - v[0], k * u[1] - v[1])
    b3.add(L, f'إذا كان u = {vec(*u)} و v = {vec(*v)} ، فإن {E(f"{k}u − v")} يساوي:', vec(*r), [vec(k * u[0] + v[0], k * u[1] + v[1]), vec(u[0] - v[0], u[1] - v[1]), vec(k * (u[0] - v[0]), k * (u[1] - v[1])) if (k * (u[0] - v[0]), k * (u[1] - v[1])) != r else vec(r[0] + 1, r[1])], 'نضرب في العدد ثم نطرح المركبات المتناظرة.')
def t_dot(L):
    u = (random.randint(-5, 6), random.randint(-5, 6)); v = (random.randint(-5, 6), random.randint(-5, 6))
    d = u[0] * v[0] + u[1] * v[1]
    b3.add(L, f'الضرب الداخلي للمتجهين {vec(*u)} و {vec(*v)} :', n(d), [n(u[0] * v[1] + u[1] * v[0]) if u[0] * v[1] + u[1] * v[0] != d else n(d + 2), n(-d) if d else '1', vec(u[0] * v[0], u[1] * v[1])], 'u · v = a₁a₂ + b₁b₂.')
def t_perpv(L):
    a, b_ = random.choice([(2, 3), (4, 1), (3, 5), (1, 6), (2, -5)]); c = random.choice([2, 3, 4, -2]); k = random.randint(0, 1)
    v1 = (a, b_); x = Fr(-b_ * c * (1 if k == 0 else 1), a)
    b3.add(L, f'قيمة k التي تجعل المتجهين {vec(a, b_)} و {E("⟨k, " + n(c) + "⟩")} متعامدين:', n(Fr(-b_ * c, a)), [n(Fr(b_ * c, a)), n(Fr(-a * c, b_)), n(Fr(a, b_))], f'{a}k + {n(b_)} × {n(c)} = 0.')
def t_pts(L):
    A = (random.randint(-5, 5), random.randint(-5, 5)); B = (random.randint(-5, 5), random.randint(-5, 5))
    b3.add(L, f'الصورة الإحداثية للمتجه AB حيث A{E(f"({n(A[0])}, {n(A[1])})")} و B{E(f"({n(B[0])}, {n(B[1])})")} :', vec(B[0] - A[0], B[1] - A[1]), [vec(A[0] - B[0], A[1] - B[1]) if A != B else vec(1, 1), vec(A[0] + B[0], A[1] + B[1]), vec(B[1] - A[1], B[0] - A[0]) if B[1] - A[1] != B[0] - A[0] else vec(B[0] - A[0] + 1, B[1] - A[1])], 'AB = ⟨x₂ − x₁, y₂ − y₁⟩.')
def t_cross(L):
    u = [random.randint(-3, 3) for _ in range(3)]; v = [random.randint(-3, 3) for _ in range(3)]
    c = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if c == (0, 0, 0): return
    b3.add(L, f'الضرب الاتجاهي {E("u × v")} حيث u = {vec(*u)} و v = {vec(*v)} :', vec(*c), [vec(*[-x for x in c]), vec(u[0] * v[0], u[1] * v[1], u[2] * v[2]), vec(c[0], -c[1], c[2]) if c[1] else vec(c[0] + 1, c[1], c[2])], 'باستخدام المحددة: i(u₂v₃ − u₃v₂) − j(u₁v₃ − u₃v₁) + k(u₁v₂ − u₂v₁).')
fill(b3, L, M3T[4], [t_mag, t_vadd, t_dot, t_perpv, t_pts, t_cross])

L = M3[5]
concept(b3, L, [
 ('في الإحداثيات القطبية (r, θ) يمثل r :', 'بُعد النقطة عن القطب', ['الزاوية', 'الإحداثي x', 'الإحداثي y'], 'θ الزاوية مع المحور القطبي.'),
 ('العلاقة بين الإحداثيات القطبية والديكارتية: x يساوي:', 'r cosθ', ['r sinθ', 'r tanθ', 'r/cosθ'], 'و y = r sinθ.'),
 ('التمثيل القطبي للمعادلة r = 3 هو:', 'دائرة مركزها القطب ونصف قطرها 3', ['مستقيم', 'قطع مكافئ', 'نقطة واحدة'], 'كل النقاط على بعد 3 من القطب.'),
 ('الصورة المثلثية للعدد المركب a + bi هي:', 'r(cosθ + i sinθ)', ['r(sinθ + i cosθ)', 'r cosθ + sinθ', 'a(cosθ + i sinθ)'], 'r = √(a² + b²).'),
])
def t_p2r(L):
    r = random.choice([2, 4, 6, 8]); th = random.choice([0, 30, 60, 90, 120, 150, 180, 270, 45])
    tbl = {0: ('1', '0'), 30: ('√3/2', '½'), 45: ('√2/2', '√2/2'), 60: ('½', '√3/2'), 90: ('0', '1'), 120: ('−½', '√3/2'), 150: ('−√3/2', '½'), 180: ('−1', '0'), 270: ('0', '−1')}
    def mul(r, s):
        if s == '0': return '0'
        sgn = '−' if s.startswith('−') else ''; s = s.lstrip('−')
        if s == '1': return f'{sgn}{r}'
        if s == '½': return f'{sgn}{r//2}'
        num = s.split('/')[0]; return f'{sgn}{r//2 if r//2!=1 else ""}{num}'
    xs, ys = mul(r, tbl[th][0]), mul(r, tbl[th][1])
    b3.add(L, f'الإحداثيات الديكارتية للنقطة القطبية {E(f"({r}, {th}°)")} :', E(f'({xs}, {ys})'), [E(f'({ys}, {xs})') if xs != ys else E(f'({xs}, −{ys})'), E(f'({r}, {th})'), E(f'({mul(r, tbl[th][0]).lstrip("−") if xs.startswith("−") else "−" + xs if xs != "0" else "1"}, {ys})')], 'x = r cosθ ، y = r sinθ.')
def t_r2p(L):
    x, y = random.choice([(3, 4), (5, 12), (6, 8), (0, 5), (-6, 8), (8, -15), (1, 1), (2, 2)])
    b3.add(L, f'قيمة r الموجبة للنقطة الديكارتية {E(f"({n(x)}, {n(y)})")} عند تحويلها إلى الصورة القطبية:', sqrt_s(x * x + y * y), [str(abs(x) + abs(y)), sqrt_s(x * x + y * y + 2), str(x * x + y * y)], 'r = √(x² + y²).')
def t_cmod(L):
    a, b_ = random.choice([(3, 4), (5, 12), (1, 1), (6, -8), (-3, 4), (1, 3)])
    b3.add(L, f'مقياس العدد المركب {E(cx(a, b_))} :', sqrt_s(a * a + b_ * b_), [str(abs(a) + abs(b_)), str(a * a + b_ * b_), sqrt_s(a * a + b_ * b_ + 1)], '∣z∣ = √(a² + b²).')
def t_demoivre(L):
    r, th, k = random.choice([(2, 30, 3), (2, 45, 4), (3, 60, 2), (2, 90, 3), (1, 30, 6), (2, 60, 3)])
    b3.add(L, f'باستخدام نظرية ديموافر، {E(f"[{r}(cos {th}° + i sin {th}°)]^{k}")} يساوي:', E(f'{r**k}(cos {th*k}° + i sin {th*k}°)'), [E(f'{r*k}(cos {th*k}° + i sin {th*k}°)'), E(f'{r**k}(cos {th}° + i sin {th}°)'), E(f'{r**k}(cos {th+k}° + i sin {th+k}°)')], '[r(cosθ + i sinθ)]ⁿ = rⁿ(cos nθ + i sin nθ).')
fill(b3, L, M3T[5], [t_p2r, t_r2p, t_cmod, t_demoivre])

L = M3[6]
concept(b3, L, [
 ('في التوزيع الطبيعي تقع نسبة البيانات ضمن انحراف معياري واحد عن المتوسط تقريباً:', '68%', ['95%', '99.7%', '50%'], 'القاعدة التجريبية 68–95–99.7.'),
 ('في التوزيع الطبيعي تقع نسبة البيانات ضمن انحرافين معياريين عن المتوسط تقريباً:', '95%', ['68%', '99.7%', '34%'], 'القاعدة التجريبية.'),
 ('المقياس الأقل تأثراً بالقيم المتطرفة:', 'الوسيط', ['المتوسط الحسابي', 'المدى', 'المجموع'], 'يعتمد على ترتيب البيانات.'),
 ('الدراسة التي يلاحظ فيها الباحث دون التأثير في المشاركين تسمى:', 'دراسة قائمة على الملاحظة', ['تجربة', 'محاكاة', 'استبانة متحيزة'], 'في التجربة يُطبق معالجة.'),
 ('العينة التي يكون فيها لكل فرد من المجتمع فرصة متساوية للاختيار:', 'عينة عشوائية بسيطة', ['عينة ملائمة', 'عينة متحيزة', 'عينة تطوعية'], 'تقلل التحيز.'),
])
def t_stats(L):
    data = sorted(random.sample(range(2, 30), random.choice([5, 6, 7]))); k = random.choice(['mean', 'median', 'range'])
    shown = random.sample(data, len(data))
    if k == 'mean':
        s = sum(data)
        if s % len(data): data[-1] += len(data) - s % len(data); shown = random.sample(data, len(data))
        m = Fr(sum(data), len(data))
        b3.add(L, f'المتوسط الحسابي للبيانات: {E("، ".join(map(str, shown)))} :', n(m), [n(m + 1), n(Fr(data[len(data)//2])) if data[len(data) // 2] != m else n(m - 1), n(Fr(sum(data), len(data) - 1))], 'مجموع القيم ÷ عددها.')
    elif k == 'median':
        L_ = len(data); med = Fr(data[L_ // 2]) if L_ % 2 else Fr(data[L_ // 2 - 1] + data[L_ // 2], 2)
        b3.add(L, f'الوسيط للبيانات: {E("، ".join(map(str, shown)))} :', n(med), [n(Fr(sum(data), L_)) if Fr(sum(data), L_) != med else n(med + 1), str(shown[L_ // 2]) if shown[L_ // 2] != med else n(med + 2), n(med - 1)], 'نرتب البيانات ونأخذ القيمة الوسطى.')
    else: b3.add(L, f'المدى للبيانات: {E("، ".join(map(str, shown)))} :', str(data[-1] - data[0]), [str(data[-1]), str(data[-1] + data[0]), str(data[-1] - data[1])], 'أكبر قيمة − أصغر قيمة.')
def t_z(L):
    mu, sd = random.choice([(70, 10), (50, 5), (100, 15), (80, 4)]); z = random.choice([-2, -1, 1, 2, 1.5, -1.5])
    x = mu + z * sd
    b3.add(L, f'في توزيع طبيعي متوسطه {mu} وانحرافه المعياري {sd} ، ما القيمة المعيارية (z) للقيمة {f(x)} ؟', f(z), [f(-z), f(z * 2), f(x / mu, 2)], 'z = (x − μ)/σ.')
def t_var(L):
    data = random.choice([[2, 4, 4, 4, 5, 5, 7, 9], [1, 3, 5, 7], [2, 4, 6, 8, 10], [5, 5, 5, 5], [1, 2, 3, 4, 5]])
    m = Fr(sum(data), len(data)); var = sum((Fr(x) - m) ** 2 for x in data) / len(data)
    b3.add(L, f'التباين (للمجتمع) للبيانات: {E("، ".join(map(str, data)))} :', n(var), [n(var + 1), n(m), n(var * 2) if var else '1'], 'σ² = Σ(x − μ)²/n.')
def t_normal(L):
    mu, sd = random.choice([(60, 8), (75, 5), (500, 100)]); k = random.choice([1, 2])
    b3.add(L, f'درجات اختبار تتوزع طبيعياً بمتوسط {mu} وانحراف معياري {sd} ، ما النسبة التقريبية للدرجات بين {mu-k*sd} و {mu+k*sd} ؟', '68%' if k == 1 else '95%', ['95%' if k == 1 else '68%', '99.7%', '50%'], 'القاعدة التجريبية.')
fill(b3, L, M3T[6], [t_stats, t_z, t_var, t_normal])

L = M3[7]
concept(b3, L, [
 ('تكون النهاية موجودة عند نقطة إذا:', 'تساوت النهايتان من اليمين ومن اليسار', ['كانت الدالة معرفة عند النقطة فقط', 'كانت النهاية من اليمين فقط موجودة', 'كانت الدالة متصلة دائماً'], 'شرط وجود النهاية.'),
 ('الدالة متصلة عند x = c إذا:', 'كانت f(c) معرفة والنهاية موجودة وتساوي f(c)', ['كانت f(c) معرفة فقط', 'كانت النهاية موجودة فقط', 'كانت كثيرة حدود فقط'], 'شروط الاتصال الثلاثة.'),
])
def t_lsub(L):
    cs = [random.choice([1, 2, -1, 3]), random.randint(-5, 5), random.randint(-6, 6)]; a = random.randint(-3, 4)
    v = peval(cs, a)
    b3.add(L, f'قيمة {E(f"lim (x → {n(a)}) ({poly(cs)})")} :', n(v), [n(peval(cs, -a)) if peval(cs, -a) != v else n(v + 2), n(v + 1), n(cs[2]) if cs[2] != v else n(v - 3)], 'نعوّض مباشرة لأن كثيرات الحدود متصلة.')
def t_l00(L):
    a = random.choice([x for x in range(-6, 7) if x]); k = random.choice(['sq', 'q'])
    if k == 'sq': b3.add(L, f'قيمة {E(f"lim (x → {n(a)}) (x² − {a*a})/(x {sg(-a)})")} :', n(2 * a), [n(a), '0', 'غير موجودة'], f'نحلل البسط: (x − {n(a)})(x + {n(a)}) ثم نختصر ونعوض.')
    else:
        b_ = random.choice([x for x in range(-5, 6) if x != -a])
        b3.add(L, f'قيمة {E(f"lim (x → {n(a)}) ({poly([1, -(a - b_) if False else (b_ - a), -a * b_])})/(x {sg(-a)})")} :', n(a + b_), [n(b_), n(a - b_) if a - b_ != a + b_ else n(a + b_ + 1), '0' if a + b_ else '1'], f'البسط = (x − {n(a)})(x {sg(b_)}) ، نختصر ثم نعوض.')
def t_linf(L):
    a, b_ = random.randint(1, 7), random.randint(1, 6); k = random.choice(['eq', 'lt', 'gt'])
    if k == 'eq': b3.add(L, f'قيمة {E(f"lim (x → ∞) ({poly([a, 3, 0])})/({poly([b_, 0, -1])})")} :', n(Fr(a, b_)), ['0', '∞', n(Fr(b_, a)) if Fr(b_, a) != Fr(a, b_) else '1'], 'الدرجتان متساويتان: نسبة المعاملين الرئيسين.')
    elif k == 'lt': b3.add(L, f'قيمة {E(f"lim (x → ∞) ({poly([a, 1])})/({b_}x² + 5)")} :', '0', [n(Fr(a, b_)), '∞', '1'], 'درجة البسط أقل من درجة المقام.')
    else: b3.add(L, f'قيمة {E(f"lim (x → ∞) ({poly([a, 0, -1, 0])})/({poly([b_, 0, 2])})")} :', '∞', ['0', n(Fr(a, b_)), '1'], 'درجة البسط أكبر من درجة المقام (والمعاملان موجبان).')
fill(b3, L, M3T[7], [t_lsub, t_l00, t_linf])

L = M3[8]
concept(b3, L, [
 ('مشتقة الدالة الثابتة:', '0', ['1', 'الثابت نفسه', 'x'], 'لا تتغير.'),
 ('ميل المماس لمنحنى الدالة عند نقطة يساوي:', 'قيمة المشتقة عند تلك النقطة', ['قيمة الدالة عند النقطة', 'التكامل', 'المقطع الصادي'], 'التفسير الهندسي للمشتقة.'),
 ('إذا كانت s(t) دالة الموقع، فإن مشتقتها تمثل:', 'السرعة المتجهة', ['التسارع', 'المسافة', 'الزمن'], 'v(t) = s′(t).'),
 ('التكامل المحدد لدالة موجبة على فترة يمثل:', 'المساحة تحت المنحنى في تلك الفترة', ['ميل المماس', 'القيمة العظمى', 'طول المنحنى'], 'التفسير الهندسي للتكامل.'),
])
def t_deriv(L):
    cs = [random.choice([1, 2, 3, -1, 4]), random.randint(-5, 5), random.randint(-6, 6), random.randint(-9, 9)]; cut = random.randint(0, 1); cs = cs[cut:]
    d = [c * (len(cs) - 1 - i) for i, c in enumerate(cs[:-1])]; k = random.choice(['expr', 'val'])
    if k == 'expr': b3.add(L, f'مشتقة الدالة {E("f(x) = " + poly(cs))} :', E("f′(x) = " + poly(d)), [E("f′(x) = " + poly(cs[:-1])), E("f′(x) = " + poly([c * (len(cs) - i) for i, c in enumerate(cs[:-1])])), E("f′(x) = " + poly(d[:-1] + [d[-1] + cs[-1]])) if cs[-1] else E("f′(x) = " + poly(d + [1]))], 'قاعدة القوة: (xⁿ)′ = n xⁿ⁻¹.')
    else:
        x = random.randint(-2, 3); v = peval(d, x)
        b3.add(L, f'ميل المماس لمنحنى {E("f(x) = " + poly(cs))} عند x = {n(x)} :', n(v), [n(peval(cs, x)) if peval(cs, x) != v else n(v + 2), n(v + 1), n(-v) if v else '3'], f'f′(x) = {poly(d)} ← f′({n(x)}).')
def t_crit(L):
    a = random.choice([1, 2, -1, 3]); h = random.randint(-4, 4); c = random.randint(-5, 5)
    cs = [a, -2 * a * h, c]
    b3.add(L, f'العدد الحرج للدالة {E("f(x) = " + poly(cs))} :', E(f'x = {n(h)}'), [E(f'x = {n(-h)}') if h else E('x = 1'), E(f'x = {n(2*h)}') if h else E('x = 2'), E(f'x = {n(c)}') if c != h else E(f'x = {n(h+3)}')], f'f′(x) = {poly([2 * a, -2 * a * h])} = 0.')
def t_integ(L):
    cs = [random.choice([1, 2, 3, 4, 6]), random.randint(-4, 4), random.randint(-5, 5)]; a, b_ = random.choice([(0, 1), (0, 2), (1, 2), (0, 3), (1, 3), (-1, 1)])
    F = lambda x: Fr(cs[0], 3) * x ** 3 + Fr(cs[1], 2) * x ** 2 + cs[2] * x
    v = F(b_) - F(a)
    b3.add(L, f'قيمة التكامل المحدد {E(f"∫ ({poly(cs)}) dx")} من {n(a)} إلى {n(b_)} :', n(v), [n(peval(cs, b_) - peval(cs, a)), n(v + 1), n(F(b_))] if F(b_) != v else [n(peval(cs, b_) - peval(cs, a)), n(v + 1), n(v * 2) if v else '2'], 'نوجد الدالة الأصلية ثم نطبق النظرية الأساسية للتفاضل والتكامل.')
def t_anti(L):
    a, p = random.choice([2, 3, 4, 6, 5]), random.randint(1, 4)
    r = Fr(a, p + 1)
    cf_ = lambda q: '' if q == 1 else (n(q) if q.denominator == 1 else f'({n(q)})')
    coef = cf_(r)
    b3.add(L, f'الدالة الأصلية (التكامل غير المحدد) للدالة {E(f"f(x) = {a}x{str(p).translate(SUP) if p>1 else ''}")} :', E(f'{coef}x{str(p+1).translate(SUP)} + C'), [E(f'{a*p}x{str(p-1).translate(SUP) if p-1>1 else ""} + C' if p > 1 else f'{a} + C'), E(f'{a}x{str(p+1).translate(SUP)} + C'), E(f'{cf_(Fr(a,p))}x{str(p+1).translate(SUP)} + C') if Fr(a, p) != r else E(f'{cf_(r+1)}x{str(p+1).translate(SUP)} + C')], '∫xⁿ dx = xⁿ⁺¹/(n + 1) + C.')
def t_vel(L):
    a, b_, c = random.choice([1, 2, 3, 5]), random.randint(-6, 6), random.randint(0, 10); t = random.randint(1, 5)
    v = 2 * a * t + b_
    b3.add(L, f'يتحرك جسم وفق دالة الموقع {E(f"s(t) = {poly([a, b_, c], 't')}")} (بالأمتار والثواني)، ما سرعته عند t = {t} s ؟', f'{n(v)} m/s', [f'{n(a*t*t+b_*t+c)} m/s' if a * t * t + b_ * t + c != v else f'{n(v+1)} m/s', f'{n(2*a)} m/s' if 2 * a != v else f'{n(v+2)} m/s', f'{n(v-b_)} m/s' if b_ else f'{n(v+3)} m/s'], f'v(t) = s′(t) = {poly([2 * a, b_], "t")}.')
fill(b3, L, M3T[8], [t_deriv, t_crit, t_integ, t_anti, t_vel])

# ---------------------------------------------------------------- الحفظ
here = os.path.dirname(os.path.abspath(__file__))
qdir = os.path.join(here, '..', 'questions'); os.makedirs(qdir, exist_ok=True)
for i, (b, order) in enumerate([(b1, M1), (b2, M2), (b3, M3)], 1):
    b.write(os.path.join(qdir, f'math{i}.txt'), order)
    print(f'رياضيات {i}:', sum(b.count(l) for l in order))
    for l in order: print('   ', b.count(l), sum(1 for q in b.lessons[l] if '|svg:' in q), l)
