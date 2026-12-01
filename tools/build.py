# -*- coding: utf-8 -*-
"""
أداة بناء صفحات الاختبارات من ملفات الأسئلة.
التشغيل (من المجلد الرئيسي للمستودع):  python3 tools/build.py
تقرأ config.json وتُنشئ صفحة HTML لكل مادة داخل مجلد site/
"""
import json, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LET = {'أ': 0, 'ب': 1, 'ج': 2, 'د': 3}
PER = 25  # عدد الأسئلة في كل اختبار

def load_section(sec):
    lessons, cur = [], None
    path = os.path.join(ROOT, sec['file'])
    for n, line in enumerate(open(path, encoding='utf-8'), 1):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        p = line.split('|')
        where = f"{sec['file']} سطر {n}"
        if p[0] == 'L':
            found = [l for l in lessons if l['name'] == p[1].strip()]
            cur = found[0] if found else {'name': p[1].strip(), 'qs': []}
            if not found: lessons.append(cur)
        elif p[0] == 'q':
            if cur is None: sys.exit(f'خطأ في {where}: يجب أن يسبق السؤالَ سطرُ درس يبدأ بـ L|')
            if len(p) not in (8, 9): sys.exit(f'خطأ في {where}: عدد الحقول {len(p)} والمطلوب 8 (أو 9 مع رسم). تأكد أنه لا توجد علامة | داخل النص.')
            opts = [x.strip() for x in p[2:6]]
            if len(set(opts)) != 4: sys.exit(f'خطأ في {where}: يوجد خياران متطابقان.')
            if p[6].strip() not in LET: sys.exit(f'خطأ في {where}: حرف الإجابة يجب أن يكون أ أو ب أو ج أو د.')
            q = {'q': p[1].strip(), 'o': opts, 'a': LET[p[6].strip()], 'e': p[7].strip(), 'l': cur['name'], 'sec': sec['id']}
            if len(p) == 9:
                extra = p[8].strip()
                if not extra.startswith('svg:'): sys.exit(f'خطأ في {where}: الحقل التاسع يجب أن يبدأ بـ svg:')
                q['svg'] = extra[4:]
            cur['qs'].append(q)
        else:
            sys.exit(f'خطأ في {where}: السطر يجب أن يبدأ بـ L| أو q|')
    return lessons

def build_subject(sub):
    sections = []
    for sec in sub['sections']:
        lessons = load_section(sec)
        need = sec['tests'] * PER
        total = sum(len(l['qs']) for l in lessons)
        if total < need:
            sys.exit(f"القسم {sec['name']}: عدد الأسئلة {total} أقل من المطلوب {need} ({sec['tests']} اختبارات × {PER}). أضف أسئلة أو قلل عدد الاختبارات في config.json")
        # توزيع الأسئلة على الدروس بنسبة عدد أسئلة كل درس
        raw = [len(l['qs']) * need / total for l in lessons]
        alloc = [int(r) for r in raw]
        for k in sorted(range(len(raw)), key=lambda k: -(raw[k] - alloc[k]))[:need - sum(alloc)]:
            alloc[k] += 1
        chosen = []
        for l, n in zip(lessons, alloc):
            qs = l['qs']; m = len(qs)
            figs = [j for j in range(m) if 'svg' in qs[j]]
            figs = [figs[int(t * len(figs) / n)] for t in range(n)] if len(figs) > n else figs
            rest = [j for j in range(m) if j not in figs]; k = n - len(figs)
            pick = [rest[int(t * len(rest) / k)] for t in range(k)] if k > 0 else []
            chosen += [qs[j] for j in sorted(figs + pick)]
        tests = []
        for t in range(sec['tests']):
            qs = chosen[t * PER:(t + 1) * PER]
            for j, q in enumerate(qs): q['id'] = f"{sec['id']}-{t}-{j}"
            ls = []
            for q in qs:
                if q['l'] not in ls: ls.append(q['l'])
            tests.append({'lessons': ls, 'qs': qs})
        sections.append({'id': sec['id'], 'name': sec['name'], 'lessons': [l['name'] for l in lessons], 'tests': tests})
        print(f"  {sec['name']}: {total} سؤالاً ← {sec['tests']} اختبارات")
    tpl = open(os.path.join(ROOT, 'tools', 'template.html'), encoding='utf-8').read()
    html = (tpl.replace('__TITLE__', sub['title']).replace('__SUBJ__', sub['key'])
               .replace('__DATA__', json.dumps({'sections': sections}, ensure_ascii=False))
               .replace('__IMG__', '{}'))
    out = os.path.join(ROOT, sub['out'])
    open(out, 'w', encoding='utf-8').write(html)
    print(f"  ✔ {sub['out']} ({round(len(html.encode())/1024)} KB)")

def bump_sw_version():
    """يغيّر رقم نسخة sw.js تلقائياً حسب محتوى الصفحات، حتى يصل التحديث لأجهزة الطلاب."""
    import hashlib, glob, re
    h = hashlib.md5()
    for fn in sorted(glob.glob(os.path.join(ROOT, 'site', '*.html'))):
        h.update(open(fn, 'rb').read())
    sw = os.path.join(ROOT, 'site', 'sw.js')
    s = open(sw, encoding='utf-8').read()
    s = re.sub(r"const VERSION = '[^']*';", f"const VERSION = 'tahsili-{h.hexdigest()[:8]}';", s)
    open(sw, 'w', encoding='utf-8').write(s)

if __name__ == '__main__':
    cfg = json.load(open(os.path.join(ROOT, 'config.json'), encoding='utf-8'))
    for sub in cfg['subjects']:
        print(sub['title'])
        build_subject(sub)
    bump_sw_version()
    print('✔ تم تحديث رقم النسخة في sw.js')
