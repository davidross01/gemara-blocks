"""Python port of gemara-blocks main@b85da51 src/lib/segmentation (rules + grammar + moveType).
Markers are parsed from markers_main.ts so the dictionary is identical."""
import re, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
def parse_markers(path=f'{HERE}/markers_main.ts'):
    t = open(path, encoding='utf-8').read()
    he_part, en_part = t.split('const RAW_EN_MARKERS')
    pat = re.compile(r"\{\s*marker:\s*(\"[^\"]*\"|'[^']*'),\s*category:\s*\"(\w+)\",\s*weight:\s*([\d.]+)(?:,\s*mechanism:\s*\"(\w+)\")?\s*\}")
    def get(s):
        out = [dict(marker=m[0][1:-1], category=m[1], weight=float(m[2]), mechanism=m[3] or None) for m in pat.findall(s)]
        return sorted(out, key=lambda d: -len(d['marker']))  # JS sort is stable
    return get(he_part), get(en_part)
HE, EN = parse_markers()
def norm_en(s):
    s = re.sub(r'<[^>]+>', ' ', s or ''); s = s.replace('‘', "'").replace('’', "'").replace('“', '"').replace('”', '"')
    return re.sub(r'\s+', ' ', s).strip().lower()
def norm_he(s):
    s = re.sub(r'<[^>]+>', ' ', s or ''); s = re.sub('[֑-ׇ]', '', s)
    return re.sub(r'\s+', ' ', s).strip()
def rule_classify(heb, eng, he_markers=HE, en_markers=EN):
    text, en = norm_he(heb), norm_en(eng)
    hits = []
    for d in he_markers:
        if d['marker'] in text: hits.append(dict(d, lang='he'))
    if en:
        for d in en_markers:
            if d['marker'] in en: hits.append(dict(d, weight=d['weight'] * 0.7, lang='en'))
    if not hits:
        wc = len(text.split())
        return 'STATEMENT', (0.35 if wc < 4 else 0.5), []
    by = {}
    for h in hits:
        by[h['category']] = 1 - (1 - by.get(h['category'], 0)) * (1 - h['weight'])
    best, bs, ru = 'STATEMENT', 0, 0
    for c, s in by.items():
        if s > bs: ru, bs, best = bs, s, c
        elif s > ru: ru = s
    conf = min(0.98, bs * (0.85 + min(0.15, (bs - ru) * 0.3)))
    return best, conf, hits
def move_type(cat, mech):
    return {'STATEMENT': 'memra', 'STORY': 'maaseh', 'ASSUMPTION': 'hava_amina', 'INQUIRY': 'baaya', 'PIVOT': 'ela_pivot', 'PROOF': 'reaya',
            'DIFFICULTY': 'kashya', 'REFUTATION': 'teyuvta', 'ANSWER': 'terutz'}.get(cat) or (
        ('chiddush' if mech == 'chiddush' else 'maskana') if cat == 'CONCLUSION' else
        ('probe' if mech in ('redundancy', 'reductio') else 'dchiya' if mech == 'dchiya' else 'kushya'))
def classify(heb, eng, **kw):
    cat, conf, hits = rule_classify(heb, eng, **kw)
    mech = next((h['mechanism'] for h in hits if h['category'] == cat and h['mechanism']), None)
    return dict(category=cat, moveType=move_type(cat, mech), mechanism=mech, confidence=conf, markers=[h['marker'] + (' (EN)' if h['lang'] == 'en' else '') for h in hits])
if __name__ == '__main__':
    import glob
    T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    ok = bad = 0
    for p in sorted(glob.glob(f'{T}/source/*.json')):
        src = json.load(open(p)); eng = json.load(open(p.replace('/source/', '/engine/')))
        for s, e in zip(src['segments'], eng['segments']):
            r = classify(s['hebrew'], s['english'])
            if (r['category'], r['moveType'], r['mechanism']) == (e['category'], e['moveType'], e['mechanism']): ok += 1
            else: bad += 1; print(s['ref'], r['category'], r['moveType'], r['mechanism'], '| engine:', e['category'], e['moveType'], e['mechanism'], e['markers'], r['markers'])
    print('match', ok, 'mismatch', bad, 'he markers', len(HE), 'en markers', len(EN))
