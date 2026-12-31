"""night/dominate_1231_check.py — 私の答え（35/20/ITA10/XLE5/FBT10/AVUV10/除く米国10）を全部の物差しで上回る形はあるか（2026-12-31・参考・ユーザー「これで間違いない？もっといい案はない？」）
回す前に固定する決め方:
- 出発点 A＝QQQM35/SMH20/ITA10/XLE5/FBT10/AVUV10/VEA7.5/VWO2.5（除く米国10 の写し）。1手＝どれかの本から 5% を別の本へ。最大2手。
  行き先は未来の筋書きの写しがある本（scenario_mix.CANDS: QQQM・SMH・ITA・FBT・XLV・AVUV・XLE・VTV・XLP・XLU・VEA・VOO・VUG）。VWO は除く米国の一部として動かさない。
- 物差し8つ: ①期待の年率 ②年15%以上 ③年5%未満（低いほど良い） ④最大下落ドル ⑤最大下落円（U.measure）
  ⑥筋書きの重み付き平均 ⑦一番悪い筋書き（scenario_mix と同じ）⑧過去の転がる20年で15%以上（U.measure）。
- 「全部で上回る」＝8つすべてで A 以上（同点可）∧ どれか1つで A より 0.1 以上良い。数と上位（①の順）を出す。
- 参考に「8つのうち7つ以上で上回る」形も数える。
"""
import math, csv, datetime, json, os, subprocess, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'dominate_1231_check.json')
NOW = {'QQQM': 45, 'SMH': 20, 'AVUV': 20, 'VT': 15}
CUR, NEW = '今（main）', 'G1（30/25/ITA15/FBT10/AVUV5/XLE5/VEA10）'
NEW2 = '参考（AVUV10→VIG10）'
VIG_LAST = 200605
REF = {'参考（50/20/MISL15/AVUV5/FBT10）': {'QQQM': 50, 'SMH': 20, 'MISL': 15, 'AVUV': 5, 'FBT': 10}}

import avuv_check as AC      # noqa: E402
import avuv_swap_check as AS  # noqa: E402


def build_all():
    import mw_common as M
    import etf_forward_rank as R
    import bestpf_ext as X
    import unx_assets as U
    import upside_check as UC
    import ndx_swap_check as N
    import morefunds as MF
    from unx_final import conds
    t0 = time.time()
    prof = json.load(open(os.path.join(AS.CDIR, 'AVUV_av_profile_20261204.json')))
    er = float(prof['net_expense_ratio'])
    OVL = AC.OVL
    avuv = {m: v for m, v in M.yahoo('AVUV').items() if m <= OVL[1]}
    ks = [m for m in R.months(*OVL) if m in avuv]
    raw = {}
    for c in AC.PROXY_CANDS:
        p = AC.french_small_hibm(M, er) if c == 'FRENCH_SMALL_HIBM' else M.yahoo(c)
        kk = [m for m in ks if m in p]
        if all(m in p for m in R.months(200009, AC.SPLICE_LAST)):
            raw[c] = M.corr([avuv[m] for m in kk], [p[m] for m in kk])
    best = max(raw, key=lambda c: (raw[c], c == 'DFSVX'))
    import alloc_1022b_check as AB
    U.add_extra('MISL', AB.MISL_JA, 'ITA', AB.MISL_LAST)
    res = U.build()
    rows, chains, rows0 = res['rows'], res['chains'], res['rows0']
    r25 = [c for c in rows0 if not rows0[c].get('r7_new') and c in R.C]
    oc, od = R.C, R.DATA
    try:
        R.C = {c: oc[c] for c in r25}
        R.DATA = {c: od[c] for c in r25}
        R.C['AVUV'] = dict(ja='米国小型バリュー（Avantis）', veh='AVUV', us=True, k=0.10)
        R.DATA['AVUV'] = ('AVUV', best, AC.SPLICE_LAST)
        if best == 'FRENCH_SMALL_HIBM':
            R.EXTRA_PROXY['FRENCH_SMALL_HIBM'] = lambda: AC.french_small_hibm(M, er)
        R.JPM_MAP['AVUV'] = R.JPM_MAP['VBR']
        R.GMO_MAP['AVUV'] = list(R.GMO_MAP['VBR'])
        R.EXTRA_STYLE['AVUV'] = 'VBR'
        hold = [[h['symbol'], float(h['weight'])] for h in prof['holdings'] if h.get('symbol') and h['symbol'] != 'n/a']
        R.EXTRA_PROFILES['AVUV'] = dict(er=er, dy=float(prof['dividend_yield']), holdings=hold)
        vig = M.yahoo('VIG')
        hiop = R.french_vw('6_Portfolios_ME_OP_2x3', 'BIG HiOP', want='Average Value Weighted Returns')
        vig_c = {'VDIGX': M.yahoo('VDIGX'), 'FRENCH_BIG_HIOP_VIG': {k: v - 0.0005 / 12 for k, v in hiop.items()}}
        vk = [m for m in sorted(vig) if m > VIG_LAST]
        vig_corr = {c: M.corr([vig[m] for m in vk if m in p], [p[m] for m in vk if m in p]) for c, p in vig_c.items()
                    if all(m in p for m in R.months(200009, VIG_LAST))}
        vbest = max(vig_corr, key=vig_corr.get)
        R.EXTRA_PROXY['FRENCH_BIG_HIOP_VIG'] = lambda: vig_c['FRENCH_BIG_HIOP_VIG']
        R.EXTRA_PROXY['VDIGX'] = lambda: vig_c['VDIGX']
        R.DATA['VIG'] = ('VIG', vbest, VIG_LAST)
        sw0 = R.SAME_WINDOW
        R.SAME_WINDOW = type(sw0)(c for c in sw0 if c != 'VIG')   # つないだので短い記録の扱いから外す
        with X.sec_env():
            ext = R.main(write=False)
    finally:
        R.C, R.DATA = oc, od
        R.SAME_WINDOW = sw0
    rowsR, chainsR = ext['rows'], ext['chains']
    reg1 = {k: abs(rows['VBR'][k] - rowsR['VBR'][k]) for k in ('A1', 'A2', 'B', 'C', 'A1_gross')}
    ok1 = max(reg1.values()) <= 1e-12 and chainsR['VBR'] == chains['VBR']
    for c in ('AVUV', 'VIG'):
        rows[c], chains[c] = dict(rowsR[c]), dict(chainsR[c])
    return M, R, U, rows, chains



B = {'QQQM': 35, 'SMH': 15, 'ITA': 10, 'FBT': 5, 'XLE': 10, 'AVUV': 10, 'VEA': 15}
EXCL = {'GLD', 'GLDM', 'IAU', 'BAR', 'GDX', 'GDXJ', 'TLT', 'EDV', 'TIP', 'IEF', 'BND', 'AGG', 'UST_HEDGED_2621', 'SHV', 'BIL', 'SGOV',
        'VGLT', 'ZROZ', 'SLV', 'SIVR', 'PPLT', 'DBC', 'GSG', 'PDBC', 'USO', 'CPER', 'YEN_CASH', 'SHLD_EU', 'IFREE-NDX', 'QNDX', 'QQQ', 'VBR'}


A = {'QQQM': 35, 'SMH': 20, 'ITA': 10, 'XLE': 5, 'FBT': 10, 'AVUV': 10, 'VEA': 7.5, 'VWO': 2.5}


def main():
    import upside_check as UC
    import scenario_mix as SM
    t0 = time.time()
    M, R, U, rows, chains = build_all()
    movable = [c for c in A if c != 'VWO']
    dests = list(SM.CANDS)
    moves = [(s_, d) for s_ in movable for d in dests if d != s_]
    F = {'A': dict(A)}
    seen = {tuple(sorted(A.items()))}
    for i, m1 in enumerate(moves):
        for m2 in [None] + moves[i:]:
            f = dict(A); ok = True
            for mv in (m1, m2):
                if mv is None:
                    continue
                s_, d = mv
                if f.get(s_, 0) < 5:
                    ok = False; break
                f[s_] -= 5; f[d] = f.get(d, 0) + 5
            if not ok:
                continue
            f = {k: v for k, v in f.items() if v > 0}
            k = tuple(sorted(f.items()))
            if k in seen:
                continue
            seen.add(k)
            F['/'.join(f'{a}{b:g}' for a, b in k)] = f
    mega = U.mega_map(rows, sorted({a for f in F.values() for a in f} | {'VOO'}))
    tab = U.measure(F, rows, chains, mega=mega)
    ch_jpy, _ = U.jpy_chains(chains)
    tabj = U.measure(F, rows, ch_jpy, mega=mega)
    W = UC.W_CRASH
    Asm, infl, years, _s, _sec = SM.load()
    cands = SM.CANDS
    RR = np.array([(1 + Asm[c]) / (1 + infl) - 1 for c in cands])
    yr = np.array(years)
    masks = {}
    for k, (ws, p) in SM.SCN.items():
        m = np.zeros(len(yr), bool)
        for a1, b1 in ws:
            m |= (yr >= a1) & (yr <= b1)
        masks[k] = (m, p)
    def scen(f):
        g = {}
        for c, v in f.items():
            c2 = 'VEA' if c == 'VWO' else c
            g[c2] = g.get(c2, 0) + v
        w = np.array([g.get(c, 0) / sum(g.values()) for c in cands])
        r = w @ RR
        vals = {}
        for k, (m, p) in masks.items():
            x = r[m]; x = x[~np.isnan(x)]
            vals[k] = float(np.expm1(np.log1p(x).mean()))
        ev = float(np.expm1(sum(p * np.log1p(vals[k]) for k, (m, p) in masks.items())))
        return 100 * ev, 100 * min(vals.values())
    def metrics(nm):
        u, j = tab[W][nm], tabj[W][nm]
        ev, wst = scen(F[nm])
        return [u['π加重の平均の年率'], u['P15π'], -u['P5π（5%未満）'], u['最大下落'], j['最大下落'], ev, wst, u['過去の転がる20年で15%以上']]
    labels = ['期待の年率', '年15%以上', '年5%未満（符号反転）', '最大下落ドル', '最大下落円', '筋書きの平均', '一番悪い筋書き', '過去の20年で15%以上']
    base = metrics('A')
    dom, near = [], []
    allm = {}
    for nm in F:
        if nm == 'A':
            continue
        x = metrics(nm); allm[nm] = x
        ge = [xi >= bi - 1e-9 for xi, bi in zip(x, base)]
        better = any(xi >= bi + 0.1 for xi, bi in zip(x, base))
        if all(ge) and better:
            dom.append(nm)
        elif sum(ge) >= 7:
            near.append(nm)
    rd = lambda x: dict(zip(labels, [round(v, 2) for v in x]))
    dom.sort(key=lambda nm: -allm[nm][0]); near.sort(key=lambda nm: -allm[nm][0])
    res = dict(形の数=len(F), A=rd(base), 全部で上回る形の数=len(dom), 全部で上回る形=[dict(形=nm, **rd(allm[nm])) for nm in dom[:15]],
               七つ以上で上回る形の数=len(near), 七つ以上の上位=[dict(形=nm, 負けた物差し=[labels[i] for i, (xi, bi) in enumerate(zip(allm[nm], base)) if xi < bi - 1e-9], **rd(allm[nm])) for nm in near[:15]],
               秒=round(time.time() - t0))
    json.dump(dict(generated=datetime.date.today().isoformat(), tool='night/dominate_1231_check.py', **res), open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str)[:6000])


if __name__ == '__main__':
    main()
