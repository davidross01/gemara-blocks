import json, sys, os, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine_v2 import analyze, tokens, canon, kinds_for
from common import CORE, same
T = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
def load():
    out = []
    for p in sorted(glob.glob(f'{T}/source/*.json')):
        sid = os.path.basename(p)[:-5]
        out.append((sid, json.load(open(p)), json.load(open(f'{T}/ai/{sid}.json'))))
    return out
DATA = load()
def ai_starts(src, ai):
    segw = [[canon(t) for t in tokens(s['hebrew'])] for s in src['segments']]
    refidx = {s['ref']: i for i, s in enumerate(src['segments'])}
    res = []; last = (0, -1)
    for m in ai['moves']:
        si = refidx[m['sefaria_segments'][0]]
        fw = [c for c in (canon(t) for t in tokens(m['start_aramaic'])) if c]
        sw = segw[si]; wi = None
        for k in (len(fw), 4, 3, 2, 1):
            f = fw[:k]
            c = [i for i in range(len(sw) - len(f) + 1) if sw[i:i + len(f)] == f]
            if c:
                after = [i for i in c if (si, i) > last]
                wi = (after or c)[0]; break
        if wi is None: raise SystemExit(f'cannot place {m}')
        res.append((m, si, wi)); last = (si, wi)
    return res
AIPOS = {sid: ai_starts(src, ai) for sid, src, ai in DATA}
BASE = None
def run(rules):
    tot = dict(blocks=0, moves=0, agree=0, ai_starts=0, start_hit=0, inner=0, inner_hit=0, app_starts=0, app_hit=0, merged=0, merged_full=0, merged_part=0, spk=0, spk_agree=0)
    per = {}; blocks_all = {}
    for sid, src, ai in DATA:
        bl = analyze(src['segments'], rules); blocks_all[sid] = bl
        tot['blocks'] += len(bl)
        pos = AIPOS[sid]
        aiset = collections.defaultdict(list)
        for m, si, wi in pos: aiset[si].append(wi)
        for m, si, wi in pos:
            tot['moves'] += 1
            segbl = [x for x in bl if x['seg'] == si]
            b = ([x for x in segbl if x['a'] <= wi] or segbl)[-1]
            ok = same(CORE[m['move_type']], b['mt'])
            tot['agree'] += ok
            m['_app'] = b
            hit = any(x['seg'] == si and abs(x['a'] - wi) <= 1 for x in bl) or wi <= 1
            tot['ai_starts'] += 1; tot['start_hit'] += hit
            if wi > 1:
                tot['inner'] += 1; tot['inner_hit'] += any(x['seg'] == si and abs(x['a'] - wi) <= 1 for x in bl)
            sl = m.get('speaker_layer', '')
            al = 'named' if 'named' in sl else 'tannaitic' if 'tanna' in sl else 'stam'
            tot['spk'] += 1; tot['spk_agree'] += (al == b['speaker'])
        for x in bl:
            tot['app_starts'] += 1
            tot['app_hit'] += (x['a'] <= 1) or any(abs(x['a'] - wi) <= 1 for wi in aiset[x['seg']])
        for si, ws in aiset.items():
            inner = [w for w in ws if w > 1]
            if len(ws) > 1 and inner:
                tot['merged'] += 1
                got = [w for w in inner if any(x['seg'] == si and abs(x['a'] - w) <= 1 for x in bl)]
                if len(got) == len(inner): tot['merged_full'] += 1
                elif got: tot['merged_part'] += 1
    return tot, blocks_all
def summary(t):
    return dict(blocks=t['blocks'], label_agree=t['agree'], label_pct=round(100 * t['agree'] / t['moves'], 1),
                boundary_recall=round(100 * t['start_hit'] / t['ai_starts'], 1), inner_found=t['inner_hit'], inner_total=t['inner'],
                boundary_precision=round(100 * t['app_hit'] / t['app_starts'], 1), merged_full=t['merged_full'], merged_part=t['merged_part'], merged=t['merged'],
                speaker_agree=round(100 * t['spk_agree'] / t['spk'], 1))
if __name__ == '__main__':
    t, _ = run(set()); print('baseline', summary(t))
    t, _ = run({'S1'}); print('S1', summary(t))
