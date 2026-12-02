# -*- coding: utf-8 -*-
"""在 Actions runner 上下载 ECDICT，只保留 vocab_request.json 需要的词：
输出 tmp/vocab_dict.json：原词 → {lemma, via, pos, zh, bnc, frq}
利用 exchange 字段把 books/doing/did 等变形还原到原形。
"""
import csv, json, os, re, urllib.request, sys

csv.field_size_limit(10 ** 9)
req = json.load(open('tools/vocab_request.json', encoding='utf-8'))
WANT = set(req['words'])
print('需要查询', len(WANT), '词', flush=True)

URLS = [
    'https://raw.githubusercontent.com/skywind3000/ECDICT/master/ecdict.csv',
    'https://cdn.jsdelivr.net/gh/skywind3000/ECDICT@master/ecdict.csv',
    'https://fastly.jsdelivr.net/gh/skywind3000/ECDICT@master/ecdict.csv',
]
PATH = '/tmp/ecdict.csv'
for u in URLS:
    try:
        print('download', u, flush=True)
        r = urllib.request.urlopen(urllib.request.Request(
            u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=600)
        with open(PATH, 'wb') as f:
            while True:
                b = r.read(1024 * 1024)
                if not b:
                    break
                f.write(b)
        print('  size', os.path.getsize(PATH), flush=True)
        if os.path.getsize(PATH) > 10_000_000:
            break
    except Exception as e:
        print('  fail', repr(e), flush=True)
else:
    raise SystemExit('ECDICT 下载失败')

direct = {}
form_map = {}
nrows = 0
with open(PATH, encoding='utf-8', newline='') as f:
    for row in csv.DictReader(f):
        nrows += 1
        w = (row.get('word') or '').lower().strip()
        if not w:
            continue
        if w in WANT:
            direct[w] = row
        ex = row.get('exchange') or ''
        for seg in ex.split('/'):
            if ':' not in seg:
                continue
            k, v = seg.split(':', 1)
            for x in re.split(r'[,;]', v):
                x = x.strip().lower()
                if x in WANT and x not in form_map:
                    form_map[x] = (w, k, row)
print('扫描', nrows, '行｜直接命中', len(direct), '｜变形命中', len(form_map), flush=True)

POS_RE = re.compile(r'^\s*([a-z]+\.)\s*', re.I)


def clean(tr):
    if not tr:
        return '', ''
    first = tr.split('\n')[0].strip()
    m = POS_RE.match(first)
    pos = m.group(1).replace('.', '').lower() if m else ''
    first = POS_RE.sub('', first).strip()
    first = re.split(r'\[网络\]', first)[0].strip()
    parts = [p.strip() for p in re.split(r'[；;，,]', first) if p.strip()]
    # 去掉「(语)」「<口>」之类括注
    parts = [re.sub(r'[（(].*?[)）]', '', p).strip() for p in parts]
    parts = [p for p in parts if p and len(p) < 18]
    zh = '；'.join(parts[:3])[:26]
    return pos, zh


out = {}
miss = []
for w in sorted(WANT):
    if w in direct:
        lemma, via, row = w, 'self', direct[w]
    elif w in form_map:
        lemma, via, row = form_map[w][0], form_map[w][1], form_map[w][2]
    else:
        miss.append(w)
        continue
    pos, zh = clean(row.get('translation') or '')
    if not zh:
        miss.append(w)
        continue
    try:
        bnc = int(row.get('bnc') or 0)
    except Exception:
        bnc = 0
    try:
        frq = int(row.get('frq') or 0)
    except Exception:
        frq = 0
    out[w] = {'lemma': lemma, 'via': via, 'pos': pos, 'zh': zh,
              'bnc': bnc, 'frq': frq}

os.makedirs('tmp', exist_ok=True)
json.dump(out, open('tmp/vocab_dict.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print('输出', len(out), '词｜未命中', len(miss), flush=True)
print('未命中样例', miss[:25], flush=True)
print('样例', [(k, out[k]) for k in list(out)[:8]], flush=True)
