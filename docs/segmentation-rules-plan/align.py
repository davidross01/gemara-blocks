"""Locate each AI move's start inside the Sefaria segments (character offset in normalized Hebrew)."""
import json, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baseline import norm_he
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
def strip_punct(s): return re.sub(r'[^א-ת\s\'"׳״]', ' ', s)
def words(s): return re.sub(r'\s+', ' ', strip_punct(norm_he(s))).strip()
def load():
    out = []
    for p in sorted(glob.glob(f'{T}/source/*.json')):
        sid = os.path.basename(p)[:-5]
        src = json.load(open(p)); ai = json.load(open(f'{T}/ai/{sid}.json'))
        out.append((sid, src, ai))
    return out
def find_start(seg_text_words, frag):
    """return word index in seg where frag starts, or None"""
    sw = seg_text_words.split(); fw = words(frag).split()
    for k in (len(fw), 4, 3, 2):
        f = fw[:k]
        if not f: continue
        hits = [i for i in range(len(sw) - len(f) + 1) if sw[i:i + len(f)] == f]
        if len(hits) >= 1: return hits[0], len(hits)
    return None, 0
def ai_moves_positioned(src, ai):
    """list of (move, seg_index, word_index) for each AI move start"""
    refidx = {s['ref']: i for i, s in enumerate(src['segments'])}
    segw = [words(s['hebrew']) for s in src['segments']]
    res = []; last = (0, -1)
    for m in ai['moves']:
        si = refidx.get(m['sefaria_segments'][0])
        if si is None: res.append((m, None, None)); continue
        wi, n = find_start(segw[si], m['start_aramaic'])
        if wi is not None and n > 1:  # ambiguous, pick the first after previous start
            sw = segw[si].split(); fw = words(m['start_aramaic']).split()[:4]
            cands = [i for i in range(len(sw) - len(fw) + 1) if sw[i:i + len(fw)] == fw and (si, i) > last]
            if cands: wi = cands[0]
        res.append((m, si, wi)); 
        if wi is not None: last = (si, wi)
    return res
if __name__ == '__main__':
    miss = 0; tot = 0
    for sid, src, ai in load():
        for m, si, wi in ai_moves_positioned(src, ai):
            tot += 1
            if wi is None: miss += 1; print(sid, m['n'], m['sefaria_segments'], m['start_aramaic'])
    print('moves', tot, 'not located', miss)
