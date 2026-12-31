"""night/addetf_1230_check.py — B（35/15/ITA10/FBT5/XLE10/AVUV10/VEA15）より良くなる ETF はあるかを探す（2026-12-30・参考・ユーザー「これよりも良くなる他のETFやなどがないかさらに検証して」）
回す前に固定する決め方:
- 候補: U.build の行のうち、B に無い株の ETF（金・国債・現物の商品・現金・円ヘッジ国債は方針と性質で外す）。
- 動かし方: B の7本のどれか1本から 5% を候補へ（7×候補）と、10% を候補へ（同じ）。
- 物差し（いつもの U.measure・USD・崩れあり）: 候補に残る＝π加重の平均の年率が B より上 ∧ 年5%未満が B より 0.2pt 以上悪くない ∧
  最大下落が B より 1.0pt 以上深くない ∧ 過去の転がる20年で15%以上が B より 5pt 以上低くない。
- 候補に残った形のうち平均の年率の上位8つ（同じ候補は最良の1つだけ）に、感度5本の判定（ndx_swap_check.judge・相手は B・3つの枠）と円の物差し。
"""
import math, csv, datetime, json, os, subprocess, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'addetf_1230_check.json')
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


def main():
    import ndx_swap_check as N
    t0 = time.time()
    M, R, U, rows, chains = build_all()
    full = R.months(200009, 202609)
    cands = sorted(c for c in rows if c not in B and c not in EXCL and c in chains and all(m in chains[c] for m in full))
    short = sorted(c for c in rows if c not in B and c not in EXCL and c in chains and c not in cands)
    F = {'B': dict(B)}
    for c in cands:
        for src_ in B:
            for x in (5, 10):
                if B[src_] - x < 0:
                    continue
                f = dict(B); f[src_] -= x; f[c] = x
                F[f'{c}{x}（{src_} から）'] = {k: v for k, v in f.items() if v > 0}
    mega = U.mega_map(rows, sorted({a for f in F.values() for a in f} | {'VOO'}))
    tab = U.measure(F, rows, chains, mega=mega)
    W = [k for k in tab if '崩れ' in k][0]
    b = tab[W]['B']
    key = lambda nm: tab[W][nm]
    keep = []
    for nm in F:
        if nm == 'B':
            continue
        r = key(nm)
        if (r['π加重の平均の年率'] > b['π加重の平均の年率'] and r['P5π（5%未満）'] <= b['P5π（5%未満）'] + 0.2
                and r['最大下落'] >= b['最大下落'] - 1.0 and r['過去の転がる20年で15%以上'] >= b['過去の転がる20年で15%以上'] - 5):
            keep.append(nm)
    keep.sort(key=lambda nm: -key(nm)['π加重の平均の年率'])
    best, seen = [], set()
    for nm in keep:
        c = nm.split('（')[0].rstrip('0123456789')
        if c in seen:
            continue
        seen.add(c); best.append(nm)
        if len(best) == 8:
            break
    show = lambda r: {k: (round(r[k], 2) if isinstance(r[k], float) else r[k]) for k in ('π加重の平均の年率', 'P15π', 'P5π（5%未満）', '最大下落', '過去の転がる20年で15%以上')}
    res = dict(候補=cands, 記録が足りず外した=short, 形の数=len(F), B=show(b), 候補に残った数=len(keep),
               候補ごとの最良={c: None for c in cands})
    for c in cands:
        nms = [nm for nm in F if nm.startswith(c) and nm.split('（')[0].rstrip('0123456789') == c]
        if nms:
            bb = max(nms, key=lambda nm: key(nm)['π加重の平均の年率'])
            res['候補ごとの最良'][c] = dict(形=bb, **show(key(bb)), 残った=bb in keep)
    if best:
        F2 = {'B': dict(B), **{nm: F[nm] for nm in best}}
        k4, _ = N.chips_adj(rows, sorted({a for f in F2.values() for a in f} | {'VOO'}))
        vt = N.variants(F2, rows, chains, k4)
        ch_jpy, _ = U.jpy_chains(chains)
        tabj = U.measure(F2, rows, ch_jpy, mega=mega)
        vtj = N.variants(F2, rows, ch_jpy, k4)
        import upside_check as UC
        frames = {'USD・崩れあり（主）': (vt, UC.W_CRASH), 'USD・ドットコム級なし': (vt, UC.W_DC), '円・崩れあり': (vtj, UC.W_CRASH)}
        res['上位の判定（相手は B）'] = {nm: dict(枠ごと={fn: N.judge(v, wn, nm, 'B')['まとめ'] for fn, (v, wn) in frames.items()},
                                         USD=show(key(nm)), 円の最大下落=round(tabj[UC.W_CRASH][nm]['最大下落'], 1)) for nm in best}
        res['B の円の最大下落'] = round(tabj[UC.W_CRASH]['B']['最大下落'], 1)
    res['秒'] = round(time.time() - t0)
    json.dump(dict(generated=datetime.date.today().isoformat(), tool='night/addetf_1230_check.py', **res), open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str)[:8000])


if __name__ == '__main__':
    main()
