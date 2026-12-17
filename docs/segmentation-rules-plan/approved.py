"""Approved rule set (David, Dec 17 2026): A1-A12, B1-B17 minus B5, with the narrowed
A1, A2, A3, A6 and the A5 'hatam' fix. Wraps engine_v2.candidates; run as a script to measure."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine_v2 as E
from engine_v2 import canon, match_at, NAME_START, is_name_start
_orig = E.candidates
NARROW = set()
def _named_saying_before(toks, i):
    for j in range(0, i):
        if is_name_start(toks[j]) or canon(toks[j]) in ('אמר', 'ואמר') and j + 1 < len(toks) and canon(toks[j + 1]) in NAME_START:
            for k in range(1, 5):
                if j + k < i and canon(toks[j + k]) == 'אמר': return True
    return False
def _second_side_after(toks, i):
    for j in range(i + 2, min(len(toks), i + 16)):
        c = canon(toks[j])
        if c == 'חד' and j + 1 < len(toks) and canon(toks[j + 1]) == 'אמר': return True
        if c[:1] == 'ו' and c[1:] in NAME_START:
            for k in range(1, 5):
                if j + k < len(toks) and canon(toks[j + k]) == 'אמר': return True
    return False
def candidates(toks, rules):
    out = _orig(toks, rules)
    keep = []
    strong_at = {c[0] for c in out if c[2] == 's'}
    for c in out:
        i, rid, st, tag = c
        t = canon(toks[i])
        # A1 narrowed: the second side of a dispute (X אמר ... וY אמר) stays in the same block
        if 'N1' in NARROW and rid == 'S1':
            if t[:1] == 'ו' and _named_saying_before(toks, i): continue          # second side of the dispute
            if _second_side_after(toks, i): continue                              # first side: the dispute stays whole
            back = [canon(x) for x in toks[max(0, i - 6):i]]
            if set(back) & {'אמר', 'דאמר', 'ואמר', 'משמיה'} or any(x.startswith(('כד', 'וכד')) for x in back[-3:]): continue  # chain of transmission
        # A2 narrowed: no cut at ואמרי לה, and none where another cut follows within two words
        if 'N2' in NARROW and rid == 'S2':
            if t == 'ואמרי' and i + 1 < len(toks) and canon(toks[i + 1]) == 'לה': continue
            if any(j in strong_at for j in range(i + 1, i + 3)) and any(x[0] in range(i + 1, i + 3) and x[1] != 'S2' for x in out): continue
        # A3 narrowed: והא and אמאי no longer cut
        if 'N3' in NARROW and rid == 'S3' and tag in ('but surely', 'why'):
            continue
        # A5 fix: התם that opens a התם ... הכא comparison inside the same speaker's words
        if 'N5' in NARROW and rid == 'S5' and tag == 'there' and any(canon(x) in ('הכא', 'והכא') for x in toks[i + 1:i + 9]) \
                and not any(x[0] < i and x[1] in ('S3', 'S8') for x in out):
            continue
        # A6 narrowed: אלא cuts only after a kushya or dchiya opener earlier in the segment
        if 'N6' in NARROW and rid == 'S6' and not any(x[0] < i and x[1] in ('S3', 'S5') for x in out) and not any(
                match_at(toks, 0, ph) for ph in (['מיתיבי'], ['איתיביה'], ['ורמינהו'], ['תא', 'שמע'], ['אי', 'הכי'], ['והא'], ['דילמא'], ['התם'], ['מי', 'כתיב'])):
            continue
        keep.append(c)
    return keep
E.candidates = candidates
S = ['S1','S2','S3','S4','S5','S6','S7','S8','S9','S10','S11']
L_DOC = ['L1','L2','L3','L4','L5','L6','L7','L8','L9','L10','L12','L13','L14','L16','L17']
APPROVED = S + [l for l in L_DOC if l != 'L5']
if __name__ == '__main__':
    from evaluate import run, summary
    res = {}
    def r(name, rules, narrow):
        NARROW.clear(); NARROW.update(narrow)
        t, _ = run(set(rules)); res[name] = dict(narrow=sorted(narrow), **summary(t))
        v = res[name]
        print(f"{name:28s} blocks {v['blocks']:3d} label {v['label_agree']:3d} ({v['label_pct']:4.1f}%) inner {v['inner_found']:3d}/{v['inner_total']} prec {v['boundary_precision']:5.1f} merged {v['merged_full']}+{v['merged_part']}/{v['merged']} spk {v['speaker_agree']}")
    r('baseline', [], [])
    r('doc, all rules as written', S + L_DOC, [])
    r('approved, as written', APPROVED, [])
    for n in ('N1', 'N2', 'N3', 'N5', 'N6'):
        r('approved + ' + n, APPROVED, [n])
    r('APPROVED (all narrowings)', APPROVED, ['N1', 'N2', 'N3', 'N5', 'N6'])
    r('approved + B5 (if settled)', S + L_DOC, ['N1', 'N2', 'N3', 'N5', 'N6'])
    json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'approved_measure.json'), 'w'), indent=1, ensure_ascii=False)
