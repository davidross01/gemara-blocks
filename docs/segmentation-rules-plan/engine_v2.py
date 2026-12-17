"""Prototype of proposed rule changes for Gemara Blocks segmentation (no AI).
Each rule has an id (S = splitting, L = labels, E = explanations) and can be switched on/off,
so its effect can be measured alone against the app as it is now (baseline.py).
This is a test bench in Python, not app code."""
import re, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baseline import HE as BASE_HE, EN as BASE_EN, norm_he, norm_en

# ----------------------------------------------------------------- tokens
MINW = 2
HEADERS = {'גמ׳', "גמ'", 'מתני׳', "מתני'"}
def canon(t):
    return re.sub(r'[^א-ת׳״\'"]', '', t)
def tokens(heb):
    return [t for t in norm_he(heb).split(' ') if t]

PREFIXES = 'ודכלשה'
def tok_eq(tok, w, pre):
    c = canon(tok)
    if c == w: return True
    return bool(pre) and len(c) > 1 and c[0] in pre and c[1:] == w
def match_at(toks, i, phrase, pre='ו'):
    """phrase: list of words. First word may carry a prefix letter from pre."""
    if i + len(phrase) > len(toks): return False
    if not tok_eq(toks[i], phrase[0], pre): return False
    return all(canon(toks[i + k]) == phrase[k] for k in range(1, len(phrase)))

NAME_START = {'רב', 'רבי', 'ר׳', "ר'", 'רבן', 'רבה', 'רבא', 'אביי', 'שמואל', 'רבינא', 'עולא', 'לוי', 'זעירי', 'רבנאי', 'מר', 'שמעון', 'ריש'}
SINGLE_NAMES = {'רבה', 'רבא', 'אביי', 'שמואל', 'רבינא', 'עולא', 'לוי', 'זעירי', 'רבנאי'}
SAY = {'אמר'}
CHAIN = {'אמר', 'דאמר', 'ואמר', 'אמרי', 'משמיה'}

def is_name_start(tok):
    c = canon(tok)
    return c in NAME_START or (c[:1] == 'ו' and c[1:] in NAME_START)

# --------------------------------------------------------------- split rules
# each: list of (phrase, strength, tag). strength 'strong' (used when the rule is on) or 'weak' (only via S11)
SPLIT = {
 'S3': [(['מיתיבי'], 's', 'objection'), (['איתיביה'], 's', 'objection'), (['ורמינהו'], 's', 'contradiction'), (['רמי'], 'w', 'contradiction'),
        (['תא', 'שמע'], 's', 'ta shema'), (['ת״ש'], 's', 'ta shema'), (['איני'], 's', 'is that so'), (['אלא', 'מעתה'], 's', 'reductio'),
        (['אי', 'הכי'], 's', 'reductio'), (['ותו'], 's', 'further'), (['מאי', 'לאו'], 's', 'inference'), (['והא'], 's', 'but surely'),
        (['והכתיב'], 's', 'but it is written'), (['והתניא'], 's', 'but it was taught'), (['ומי', 'מצית', 'אמרת'], 's', 'how can you say'),
        (['מתקיף', 'לה'], 's', 'objection'), (['אמאי'], 'w', 'why')],
 'S4': [(['לא', 'קשיא'], 's', 'distinction'), (['הכא', 'במאי', 'עסקינן'], 's', 'okimta'), (['חסורי', 'מחסרא'], 's', 'emendation'),
        (['תנאי', 'היא'], 's', 'tannai hi'), (['הא', 'מני'], 's', 'tannai hi'), (['לא', 'צריכא'], 's', 'okimta'), (['איכא', 'בינייהו'], 's', 'practical difference'),
        (['הכי', 'קאמר'], 's', 'reinterpretation'), (['אין'], 'w', 'yes'), (['משום'], 'w', 'because'), (['כגון'], 'w', 'such as'),
        (['איצטריכא'], 'w', 'needed'), (['איצטריך'], 'w', 'needed'), (['חדא'], 'w', 'one')],
 'S5': [(['מי', 'כתיב'], 's', 'is it written'), (['מי', 'דמי'], 's', 'not comparable'), (['דילמא'], 's', 'perhaps'), (['דלמא'], 's', 'perhaps'),
        (['התם'], 's', 'there'), (['הא', 'אמר'], 's', 'but X said')],
 'S6': [(['אלא'], 's', 'rather')],
 'S7': [(['אי', 'תנא'], 's', 'if it taught'), (['אי', 'תני'], 's', 'if it taught'), (['מהו', 'דתימא'], 's', 'lest you say'),
        (['קא', 'סלקא', 'דעתך'], 's', 'it would enter your mind'), (['סלקא', 'דעתך'], 's', 'it would enter your mind'), (['סברוה'], 's', 'they assumed'),
        (['קא', 'משמע', 'לן'], 's', 'it teaches us'), (['קמ״ל'], 's', 'it teaches us'), (['תנא'], 'w', 'the tanna taught'), (['תני'], 'w', 'the tanna taught'),
        (['אשמעינן'], 'w', 'it teaches us')],
 'S9': [(['שמע', 'מינה'], 's', 'learn from it'), (['ש״מ'], 's', 'learn from it'), (['תיובתא'], 's', 'refutation'), (['קשיא'], 's', 'difficulty'), (['תיקו'], 's', 'let it stand')],
 'S10': [(['כדתניא'], 's', 'as was taught'), (['ותני', 'עלה'], 's', 'and it was taught on it'), (['תנו', 'רבנן'], 's', 'our rabbis taught'), (['ת״ר'], 's', 'our rabbis taught'),
         (['תלמוד', 'לומר'], 's', 'the verse says'), (['אל', 'תקרי'], 's', 'do not read'), (['דתנן'], 'w', 'as we learned'), (['דתניא'], 'w', 'as was taught')],
}
Q_END = [['מנא', 'לן'], ['מנלן'], ['מנא', 'הני', 'מילי'], ['מאי', 'טעמא'], ['מאי', 'בינייהו'], ['למאי', 'נפקא', 'מינה'], ['למאי', 'הלכתא'], ['במאי', 'קמיפלגי'], ['היכי', 'דמי']]

def candidates(toks, rules):
    """returns list of (index, rule, strength, tag)"""
    out = []
    n = len(toks)
    for i in range(1, n):
        prev = [canon(t) for t in toks[max(0, i - 4):i]]
        # S1 speaker turn
        if 'S1' in rules:
            hit = False
            if canon(toks[i]) in ('אמר', 'ואמר') and i + 1 < n and canon(toks[i + 1]) in NAME_START:
                hit = True
            elif is_name_start(toks[i]):
                c = canon(toks[i]).lstrip('ו') if canon(toks[i])[:1] == 'ו' and canon(toks[i])[1:] in NAME_START else canon(toks[i])
                rng = 1 if c in SINGLE_NAMES else 4
                for k in range(1, rng + 1):
                    if i + k < n and canon(toks[i + k]) == 'אמר':
                        hit = True; break
            if hit and not (set(prev) & CHAIN) and not any(p.startswith('כד') or p.startswith('וכד') for p in prev[-1:]):
                out.append((i, 'S1', 's', 'speaker'))
        if 'S2' in rules:
            for ph in (['אמר', 'ליה'], ['אמר', 'לו'], ['אמרו', 'לו'], ['אמרו', 'ליה'], ['אמר', 'לי'], ['אמרתי', 'לו'], ['אמר', 'להם'], ['אמר', 'להו'], ['אמרי'], ['אמר', 'לך']):
                if match_at(toks, i, ph):
                    out.append((i, 'S2', 's', 'reply')); break
        for rid, lst in SPLIT.items():
            if rid not in rules and not ('S11' in rules): continue
            for ph, st, tag in lst:
                if rid not in rules and st == 's': continue
                if not match_at(toks, i, ph): continue
                # guards
                if rid == 'S6':
                    nxt = canon(toks[i + 1]) if i + 1 < n else ''
                    if nxt in ('מעתה', 'לאו'): continue
                    if set(prev[-5:]) & {'לא', 'אין', 'אינו', 'ולא', 'בלבד', 'תקרי', 'אינה'}: continue
                if rid == 'S9':
                    if ph == ['קשיא'] and prev[-1:] == ['לא']: continue
                    if ph == ['תיובתא'] and any('תיובתא' in p for p in prev): continue
                    if any(p in ('אמר', 'ואמר') for p in prev[-3:]): continue  # the closer is the named sage's own word
                if ph == ['סלקא', 'דעתך'] and prev[-1:] == ['קא']: continue
                if ph in (['תנא'], ['תני']) and not any(canon(t) in ('אמינא',) for t in toks[max(0, i - 12):i]): continue
                st2 = st if rid in rules else 'w'
                out.append((i, rid, st2, tag)); break
        # S5 extra: X שאני -> split before X ; "לא" answering מאי לאו
        if 'S5' in rules:
            if canon(toks[i]) == 'שאני' and i - 1 >= 1 and not (i >= 2 and canon(toks[i - 2]) in NAME_START | {'אמר', 'ואמר'}):
                out.append((i - 1, 'S5', 's', 'is different'))
            if canon(toks[i]) == 'לא' and any(canon(toks[j]) == 'מאי' and j + 1 < n and canon(toks[j + 1]) == 'לאו' for j in range(max(0, i - 12), i - 1)):
                if not match_at(toks, i, ['לא', 'קשיא']):
                    out.append((i, 'S5', 's', 'no (reply)'))
        if 'S10' in rules and (canon(toks[i]).startswith('כדרב') or canon(toks[i]).startswith('וכדרב') or canon(toks[i]) in ('כדאמר', 'וכדאמר')):
            out.append((i, 'S10', 's', 'in line with'))
    if 'S8' in rules:
        for i in range(n):
            for ph in Q_END:
                if match_at(toks, i, ph):
                    j = i + len(ph)
                    if j < n - 1 and not canon(toks[j]).startswith('ד') and canon(toks[j]) not in ('לא', 'קא', 'לית', 'אית'):
                        out.append((j, 'S8', 's', 'answer after question'))
    return out

# English lead-ins (Steinsaltz's own words for the move)
EN_LEAD = [
 (r'the gemara (?:raises an objection|raises a contradiction|challenges|objects|counters|questions)', 'kushya'),
 (r'the gemara (?:rejects|refutes) (?:this|that|the) (?:proof|contention|suggestion|claim|inference)', 'dchiya'),
 (r'the gemara (?:rejects|deflects)', 'dchiya'),
 (r'the gemara (?:answers|responds|replies|resolves|explains|clarifies)', 'terutz'),
 (r'the gemara asks', 'question'),
 (r'the gemara (?:suggests|cites|brings)(?:[^.:]{0,20})(?:proof|support)', 'reaya'),
 (r'come and hear', 'tashema'),
 (r'the gemara concludes', 'shma_minah'),
 (r'the gemara infers', 'diyuk'),
 (r'(?:a dilemma was raised|raised a dilemma)', 'baaya'),
 (r'(?:the dilemma|the question) shall stand unresolved', 'teiku'),
 (r'conclude from it', 'shma_minah'),
 (r'^rather,', 'ela_pivot'),
]
LEAD_RE = re.compile(r'(?:(?<=[.:?!”"])\s+|^)(?:gemara:\s*)?((?:the gemara \w+(?: \w+){0,4})|(?:(?:rav|rabbi|rava|abaye|rabba|shmuel|rabban|ravina|mar|the rabbis|the sages)[^.:]{0,40} said(?:,| to)?[^.:]{0,30}:)|come and hear|rather,|apparently,|conclude from it)')
def en_pieces(eng):
    e = norm_en(eng)
    starts = [m.start(1) for m in LEAD_RE.finditer(e)]
    if not starts or starts[0] != 0: starts = [0] + starts
    starts = sorted(set(starts))
    return [e[a:b].strip() for a, b in zip(starts, starts[1:] + [len(e)])]
def en_lead_label(piece):
    for pat, lab in EN_LEAD:
        if re.match(r'(?:gemara:\s*)?' + pat, piece): return lab
    if re.match(r'(?:rav|rabbi|rava|abaye|rabba|shmuel|rabban|ravina|mar)\b[^.:]{0,40} said', piece): return 'named'
    return None

def split_segment(heb, eng, rules):
    toks = tokens(heb)
    start = 1 if toks and canon(toks[0]) in {canon(h) for h in HEADERS} else 0
    header = toks[0] if start else None
    cands = [c for c in candidates(toks, rules) if c[0] > start]
    strong = sorted({c[0] for c in cands if c[2] == 's'})
    weak = sorted({c[0] for c in cands if c[2] == 'w'} - set(strong))
    epieces = en_pieces(eng)
    cuts = list(strong)
    if 'S11' in rules:
        need = len(epieces) - (len(cuts) + 1)
        if need > 0 and weak:
            cuts = sorted(cuts + weak[:need])
    # guard: blocks of at least 2 words; merge cuts closer than 2 words
    final = []
    last = start
    for c in sorted(cuts):
        if c - last >= MINW and len(toks) - c >= 1:
            final.append(c); last = c
    bounds = [start] + final + [len(toks)]
    pieces = []
    for a, b in zip(bounds, bounds[1:]):
        tags = [(c[1], c[3]) for c in cands if c[0] == a]
        pieces.append(dict(a=a, b=b, toks=toks[a:b], split_by=tags))
    # English for pieces: only when counts match (or one piece)
    if len(pieces) == 1:
        pieces[0]['en'] = norm_en(eng); pieces[0]['en_lead'] = en_lead_label(epieces[0]) if epieces else None
        pieces[0]['en_aligned'] = True
    elif len(epieces) == len(pieces):
        for p, e in zip(pieces, epieces):
            p['en'] = e; p['en_lead'] = en_lead_label(e); p['en_aligned'] = True
    else:
        for p in pieces:
            p['en'] = ''; p['en_lead'] = None; p['en_aligned'] = False
    return header, toks, pieces

# ------------------------------------------------------------------ labels
CAT2MT = {'STATEMENT': 'memra', 'STORY': 'maaseh', 'ASSUMPTION': 'hava_amina', 'INQUIRY': 'baaya', 'PIVOT': 'ela_pivot', 'PROOF': 'reaya',
          'DIFFICULTY': 'kashya', 'REFUTATION': 'teyuvta', 'ANSWER': 'terutz', 'PROBE': 'probe', 'DIYUK': 'diyuk', 'SHMA': 'shma_minah', 'SOURCE': 'mishnah_baraita'}
def mt_of(cat, mech):
    if cat in CAT2MT: return CAT2MT[cat]
    if cat == 'CONCLUSION': return 'chiddush' if mech == 'chiddush' else 'maskana'
    return 'probe' if mech in ('redundancy', 'reductio') else 'dchiya' if mech == 'dchiya' else 'kushya'

def dictionaries(rules):
    he = [dict(d) for d in BASE_HE]
    en = [dict(d) for d in BASE_EN]
    def setcat(lst, marker, cat, mech='keep', weight=None):
        for d in lst:
            if d['marker'] == marker:
                d['category'] = cat
                if mech != 'keep': d['mechanism'] = mech
                if weight: d['weight'] = weight
                return
        lst.append(dict(marker=marker, category=cat, weight=weight or 0.85, mechanism=None if mech == 'keep' else mech))
    if 'L7' in rules:  # probe is its own move: asks, does not attack
        for m, mech in [('מאי טעמא', 'reason'), ('מנא הני מילי', 'source'), ('מנלן', 'source'), ('מנא לן', 'source'), ('במאי קמיפלגי', 'crux'), ('מאי בינייהו', 'practical difference'),
                        ('למאי נפקא מינה', 'practical difference'), ('היכי דמי', 'case'), ('פשיטא', 'redundancy'), ('למה לי', 'redundancy'), ('למאי הלכתא', 'redundancy')]:
            setcat(he, m, 'PROBE', mech, 0.85)
        for m in ['what is the reason', 'from where do we', 'from where is this matter derived', "isn't it obvious", 'why do i need', 'with regard to what do they disagree']:
            setcat(en, m, 'PROBE')
    if 'L8' in rules:
        for m in ['מכלל', 'דיקא נמי', 'מדקתני', 'מאי לאו', 'אלמא', 'מדקאמר', 'טעמא ד']:
            setcat(he, m, 'DIYUK', 'inference', 0.85)
        setcat(en, 'apparently', 'DIYUK')
    if 'L9' in rules:
        for m in ['שמע מינה', 'ש״מ', 'ש"מ']: setcat(he, m, 'SHMA', None, 0.9)
        for m in ['conclude from']: setcat(en, m, 'SHMA')
    if 'L10' in rules:
        for m in ['תנו רבנן', 'ת״ר', 'ת"ר', 'תניא', 'תנן', 'דתנן', 'דתניא', 'כדתניא', 'ותני עלה', 'מתני׳', 'תנא']:
            setcat(he, m, 'SOURCE', None, 0.8)
        for m in ['the sages taught', 'as it is taught in a baraita', 'as we learned in a mishna', 'we learned in a mishna', 'as it is taught']:
            setcat(en, m, 'SOURCE')
    if 'L11' in rules:
        for m in ['ההוא גברא', 'ההיא איתתא', 'הוה עובדא', 'מעשה ב', 'אשכחיה', 'באותו היום', 'פעם אחת']:
            setcat(he, m, 'STORY', None, 0.85)
        # bare "מעשה" also matches למעשה: replaced by מעשה ב
        he = [d for d in he if d['marker'] != 'מעשה']
    if 'L12' in rules:
        for m in ['אי תנא', 'אי תני', 'סברוה', 'קא סלקא דעתך']: setcat(he, m, 'ASSUMPTION', None, 0.9)
        setcat(he, 'אשמעינן', 'CONCLUSION', 'chiddush', 0.85)
    if 'L13' in rules:
        setcat(he, 'אי הכי', 'QUESTION', 'reductio-k', 0.8)
        setcat(he, 'אלא מעתה', 'QUESTION', 'reductio-k', 0.9)
        for m in ['והא', 'ומי מצית אמרת', 'ותו', 'והכתיב', 'והתניא', 'מתקיף לה']: setcat(he, m, 'QUESTION', None, 0.8)
    if 'L16' in rules:
        for m, mech in [('מי כתיב', 'other reading'), ('שאני', 'not comparable'), ('התם', 'different case'), ('הא אמר', 'counter-memra')]:
            setcat(he, m, 'QUESTION', 'dchiya', 0.8)
    if 'L14' in rules:
        for m, mech in [('לא צריכא', 'okimta'), ('איכא בינייהו', 'practical difference'), ('הכי קאמר', 'reinterpretation'), ('אמרי', 'stam answer')]:
            setcat(he, m, 'ANSWER', mech, 0.85)
    return he, en

CLOSERS = {'שמע מינה', 'ש״מ', 'תיובתא', 'קשיא', 'תיקו', 'קא משמע לן', 'קמ״ל'}
def find_marker(toks, marker, whole):
    """returns list of token positions where marker occurs"""
    if not whole:
        text = ' '.join(toks)
        return [0] if marker in text else []
    ph = marker.split(' ')
    out = []
    for i in range(len(toks)):
        if match_at(toks, i, ph, pre=PREFIXES if len(ph[0]) > 2 else 'ו'):
            out.append(i)
        elif ph[-1].endswith('ד') or marker.endswith(' ר'):
            # partial last word markers such as "טעמא ד", "תיובתא דר", "הא ר": keep substring behaviour inside the block
            if marker in ' '.join(toks[i:i + len(ph)]) and ' '.join(toks[i:i + len(ph)]).startswith(marker.split(' ')[0]):
                out.append(i)
    return out

def classify_piece(p, rules, he, en, first_in_seg):
    toks = p['toks']
    whole = 'L2' in rules
    hits = []
    for d in he:
        pos = find_marker(toks, d['marker'], whole)
        if not pos: continue
        w = d['weight']
        if 'L1' in rules:
            early = min(pos) <= 2
            late_closer = d['marker'] in CLOSERS and max(pos) >= len(toks) - 4
            if not (early or late_closer): w *= 0.4
        hits.append(dict(d, weight=w, lang='he', pos=min(pos)))
    e = p.get('en') or ''
    if e:
        for d in en:
            if d['marker'] in e:
                hits.append(dict(d, weight=d['weight'] * 0.7, lang='en', pos=None))
        if 'L3' in rules and p.get('en_lead'):
            lab = p['en_lead']
            cat = {'kushya': 'QUESTION', 'dchiya': 'QUESTION', 'terutz': 'ANSWER', 'reaya': 'PROOF', 'shma_minah': 'SHMA' if 'L9' in rules else 'CONCLUSION',
                   'diyuk': 'DIYUK' if 'L8' in rules else 'CONCLUSION', 'baaya': 'INQUIRY', 'teiku': 'INQUIRY', 'ela_pivot': 'PIVOT'}.get(lab)
            if cat:
                hits.append(dict(marker='EN lead: ' + lab, category=cat, weight=0.95, mechanism='dchiya' if lab == 'dchiya' else None, lang='en', pos=None))
    first = canon(toks[0]) if toks else ''
    if 'L7' in rules and first in ('מאי', 'ומאי') and not (len(toks) > 1 and canon(toks[1]) == 'לאו'):
        hits.append(dict(marker='מאי (opening)', category='PROBE', weight=0.75, mechanism='meaning', lang='he', pos=0))
    if 'L13' in rules and first in ('ליתני', 'וליתני', 'וניתני', 'לתני', 'ולתני', 'ונתני', 'ניתני'):
        hits.append(dict(marker=first + ' (opening)', category='QUESTION', weight=0.8, mechanism='wording', lang='he', pos=0))
    if 'L21' in rules and any(h['lang'] == 'he' and h['category'] == 'STATEMENT' and (h['pos'] or 0) <= 2 for h in hits):
        for h in hits:
            if h['lang'] == 'en' and h['marker'] in ('as it is written', 'as it is stated'):
                h['weight'] *= 0.3; h['category'] = 'STATEMENT'; h['mechanism'] = 'derasha'
    if not hits:
        return dict(cat='STATEMENT', conf=0.35 if len(toks) < 4 else 0.5, hits=[], mech=None)
    by = {}
    for h in hits:
        by[h['category']] = 1 - (1 - by.get(h['category'], 0)) * (1 - h['weight'])
    best, bs, ru = 'STATEMENT', 0, 0
    for c, s in by.items():
        if s > bs: ru, bs, best = bs, s, c
        elif s > ru: ru = s
    conf = min(0.98, bs * (0.85 + min(0.15, (bs - ru) * 0.3)))
    mech = next((h['mechanism'] for h in hits if h['category'] == best and h.get('mechanism')), None)
    return dict(cat=best, conf=conf, hits=hits, mech=mech)

SPEAKER_RE = None
def speaker_layer(toks):
    for i in range(min(3, len(toks))):
        c = canon(toks[i])
        if c in ('אמר', 'ואמר') and i + 1 < len(toks) and canon(toks[i + 1]) in NAME_START: return 'named'
        if is_name_start(toks[i]) and any(canon(t) == 'אמר' for t in toks[i + 1:i + 5]): return 'named'
    for m in ('תנו רבנן', 'ת״ר', 'תניא', 'תנן', 'מתני׳', 'תנא', 'דתנן', 'כדתניא', 'ותני'):
        if find_marker(toks[:3], m, True): return 'tannaitic'
    return 'stam'

def analyze(src_segments, rules):
    he, en = dictionaries(rules)
    blocks = []
    for si, s in enumerate(src_segments):
        if any(r.startswith('S') for r in rules):
            header, toks, pieces = split_segment(s['hebrew'], s['english'], rules)
        else:
            toks = tokens(s['hebrew']); header = None
            pieces = [dict(a=0, b=len(toks), toks=toks, split_by=[], en=norm_en(s['english']), en_lead=None, en_aligned=True)]
        for k, p in enumerate(pieces):
            if 'S' not in ''.join(rules) and True:
                pass
            if not any(r.startswith('S') for r in rules) and not any(r.startswith('L') for r in rules):
                # pure baseline: whole segment, substring matching, both languages
                from baseline import classify
                r = classify(s['hebrew'], s['english'])
                b = dict(seg=si, ref=s['ref'], a=p['a'], b=p['b'], toks=p['toks'], cat=r['category'], mt=r['moveType'], mech=r['mechanism'], conf=r['confidence'],
                         hits=[dict(marker=m, lang='en' if m.endswith('(EN)') else 'he') for m in r['markers']], split_by=[], en=p['en'], en_lead=None, why=[])
            else:
                # whole-segment text when unsplit keeps baseline matching on full segment (incl. header)
                pp = dict(p)
                if len(pieces) == 1 and 'L2' not in rules and 'L1' not in rules:
                    pp['toks'] = tokens(s['hebrew'])
                r = classify_piece(pp, rules, he, en, k == 0)
                b = dict(seg=si, ref=s['ref'], a=p['a'], b=p['b'], toks=p['toks'], cat=r['cat'], mt=mt_of(r['cat'], r['mech']), mech=r['mech'], conf=r['conf'],
                         hits=r['hits'], split_by=p['split_by'], en=p.get('en', ''), en_lead=p.get('en_lead'), why=[])
            b['speaker'] = speaker_layer(p['toks'])
            b['n_in_seg'] = len(pieces)
            blocks.append(b)
    context_pass(blocks, rules)
    return blocks

def opener(b, words):
    t = [canon(x) for x in b['toks'][:3]]
    return any(match_at(b['toks'], i, w.split(' ')) for w in words for i in range(min(2, len(b['toks']))))

QUESTIONS = {'kushya', 'probe', 'baaya'}
def context_pass(blocks, rules):
    for i, b in enumerate(blocks):
        b['base_mt'] = b['mt']
    # L6 ta shema / cited source judged by what follows
    for i, b in enumerate(blocks):
        nxt = blocks[i + 1]['base_mt'] if i + 1 < len(blocks) else None
        nxt2 = [x['base_mt'] for x in blocks[i + 1:i + 3]]
        if 'L6' in rules and (b['mt'] in ('reaya', 'mishnah_baraita') and opener(b, ['תא שמע', 'ת״ש', 'מיתיבי', 'תנן', 'תניא', 'דתנן'])):
            if set(nxt2) & {'dchiya', 'terutz', 'teyuvta', 'kashya'} or (nxt == 'memra' and blocks[i + 1]['speaker'] == 'named'):
                b['mt'] = 'kushya'; b['why'].append(('L6', 'answered'))
            elif nxt in ('shma_minah', 'maskana'):
                b['mt'] = 'reaya'; b['why'].append(('L6', 'clinched'))
    for i, b in enumerate(blocks):
        prev = blocks[i - 1] if i > 0 else None
        pm = prev['mt'] if prev else None
        # L5 reply to a proof is a deflection
        if 'L5' in rules and prev is not None and (prev['base_mt'] == 'reaya' or (prev['mt'] == 'reaya')) and b['mt'] in ('terutz', 'memra') and not opener(b, ['תא שמע', 'ת״ש']):
            b['mt'] = 'dchiya'; b['why'].append(('L5', 'after proof'))
            continue
        if 'L5' in rules and prev is not None and prev['mt'] == 'kushya' and opener(prev, ['תא שמע', 'ת״ש']) and b['mt'] in ('terutz', 'memra'):
            b['mt'] = 'dchiya'; b['why'].append(('L5', 'after ta shema'))
            continue
        if 'L5' in rules and opener(b, ['לא']) and not opener(b, ['לא קשיא', 'לא צריכא']) and any(
                any(match_at(x['toks'], j, ['מאי', 'לאו']) for j in range(len(x['toks']))) for x in blocks[max(0, i - 2):i]):
            b['mt'] = 'dchiya'; b['why'].append(('L5', 'no, after mai lav'))
            continue
        # L4 answer after a question
        if 'L4' in rules and pm in QUESTIONS and b['mt'] == 'memra' and not opener(b, ['מתני׳', 'גמ׳']):
            b['mt'] = 'terutz'; b['why'].append(('L4', 'after question'))
        # L12 tanna taught after hava amina = chiddush
        if 'L12' in rules and pm == 'hava_amina' and (opener(b, ['תנא', 'תני', 'קא משמע לן', 'קמ״ל', 'אשמעינן']) or b['mt'] in ('memra', 'terutz', 'probe')):
            b['mt'] = 'chiddush'; b['why'].append(('L12', 'after hava amina'))
    # L17 pivot only when אלא opens the block
    if 'L17' in rules:
        for b in blocks:
            if b['mt'] == 'ela_pivot' and not opener(b, ['אלא']):
                rest = [h for h in b['hits'] if h['category'] != 'PIVOT']
                if rest:
                    by = {}
                    for h in rest: by[h['category']] = 1 - (1 - by.get(h['category'], 0)) * (1 - h['weight'])
                    cat = max(by, key=by.get); mech = next((h.get('mechanism') for h in rest if h['category'] == cat and h.get('mechanism')), None)
                    b['mt'] = mt_of(cat, mech)
                else:
                    b['mt'] = 'memra'
                b['why'].append(('L17', 'אלא not at start'))

# --------------------------------------------------------------- sub-kinds
KINDS = [
 ('okimta (narrows the case)', ['הכא במאי עסקינן', 'לא צריכא', 'כגון', 'הכא במאי']),
 ('distinction (case A, case B)', ['לא קשיא', 'כאן ב', 'הא ב', 'שאני']),
 ('different tannaim (tannai hi)', ['הא מני', 'תנאי היא', 'כמאן']),
 ('emendation (chisurei mechsera)', ['חסורי מחסרא']),
 ("re-reading (hachi ka'amar)", ['הכי קאמר']),
 ('practical difference', ['איכא בינייהו', 'נפקא מינה', 'מאי בינייהו']),
 ('reductio (if so...)', ['אי הכי', 'אלא מעתה']),
 ('contradiction between sources', ['רמי', 'ורמינהו']),
 ('objection from a tannaitic source', ['מיתיבי', 'איתיביה', 'והתניא', 'והא תנן', 'והא תניא']),
 ('objection from a verse', ['והכתיב', 'מי כתיב']),
 ('redundancy (why needed?)', ['למה לי', 'פשיטא', 'למאי הלכתא']),
 ('not comparable', ['מי דמי', 'שאני']),
 ('a different reading (perhaps)', ['דילמא', 'דלמא']),
 ('asks the reason', ['מאי טעמא']),
 ('asks the source', ['מנא הני מילי', 'מנלן', 'מנא לן']),
]
def kinds_for(b):
    out = []
    for name, ms in KINDS:
        for m in ms:
            if find_marker(b['toks'][:4], m.strip(), True) or (m.endswith(' ') and any(canon(t).startswith(m.strip()) for t in b['toks'][:3])):
                out.append(name); break
    return out
