"""night/addetf2_1230_check.py — B（35/15/ITA10/FBT5/XLE10/AVUV10/VEA15）をさらに調べる: 2手の入れ替え・確かめ（2026-12-30・参考・ユーザー「さらに調べて」）
回す前に固定する決め方:
- 1手＝B の7本のどれかから 5% を、行き先11本（EPI_LONG・SHLD・EWY・XLV・MISL・IJR・VNQ・XLP・XLY・VTV・VIG）か B の別の本へ。最大2手（同じ手を2回＝10% も含む）。
  金を含む本は入れない（方針・前回は GOLDPLUS_REF を外し忘れた）。
- 候補に残る決まりは addetf_1230_check と同じ（平均の年率が上・年5%未満 +0.2pt まで・最大下落 −1.0pt まで・過去の20年で15%以上 −5pt まで）。
- 残った形の平均の年率の上位6つ（形が同じものは1つ）に、感度5本の判定（相手は B・3つの枠）と、円の転がる積立（10年・20年・deep_g4_check と同じ式）・暴落の局面（円）。
- インド（EPI）の本物の記録（2008-03〜・円）: 年率・最大下落・NASDAQ100 との相関・暦年。
"""
import math, csv, datetime, json, os, subprocess, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'addetf2_1230_check.json')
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


DEST = ['EPI_LONG', 'SHLD', 'EWY', 'XLV', 'MISL', 'IJR', 'VNQ', 'XLP', 'XLY', 'VTV', 'VIG']
CRASH = {'金融危機 2007-11〜2009-02': (200711, 200902), 'コロナ 2020-01〜03': (202001, 202003), '物価高と利上げ 2022-01〜10': (202201, 202210)}


def main():
    import ndx_swap_check as N
    import upside_check as UC
    import deep_g4_check as DG
    t0 = time.time()
    M, R, U, rows, chains = build_all()
    full = R.months(200009, 202609)
    dests = [c for c in DEST if c in chains and all(m in chains[c] for m in full)] + list(B)
    moves = [(s_, d) for s_ in B for d in dests if d != s_]
    F = {'B': dict(B)}
    def add(f):
        key = tuple(sorted((k, v) for k, v in f.items() if v > 0))
        return key
    seen = {add(B)}
    for i, m1 in enumerate(moves):
        for m2 in [None] + moves[i:]:
            f = dict(B)
            ok = True
            for mv in (m1, m2):
                if mv is None:
                    continue
                s_, d = mv
                if f.get(s_, 0) < 5:
                    ok = False; break
                f[s_] -= 5; f[d] = f.get(d, 0) + 5
            if not ok:
                continue
            k = add(f)
            if k in seen:
                continue
            seen.add(k)
            F['/'.join(f'{a}{b}' for a, b in k)] = {a: b for a, b in k}
    mega = U.mega_map(rows, sorted({a for f in F.values() for a in f} | {'VOO'}))
    tab = U.measure(F, rows, chains, mega=mega)
    W = UC.W_CRASH
    b = tab[W]['B']
    keep = [nm for nm in F if nm != 'B' and tab[W][nm]['π加重の平均の年率'] > b['π加重の平均の年率']
            and tab[W][nm]['P5π（5%未満）'] <= b['P5π（5%未満）'] + 0.2 and tab[W][nm]['最大下落'] >= b['最大下落'] - 1.0
            and tab[W][nm]['過去の転がる20年で15%以上'] >= b['過去の転がる20年で15%以上'] - 5]
    keep.sort(key=lambda nm: -tab[W][nm]['π加重の平均の年率'])
    show = lambda r: {k: (round(r[k], 2) if isinstance(r[k], float) else r[k]) for k in ('π加重の平均の年率', 'P15π', 'P5π（5%未満）', '最大下落', '過去の転がる20年で15%以上')}
    top = keep[:6]
    F2 = {'B': dict(B), **{nm: F[nm] for nm in top}}
    F2['B の VEA10→EPI'] = {'QQQM': 35, 'SMH': 15, 'ITA': 10, 'FBT': 5, 'XLE': 10, 'AVUV': 10, 'VEA': 5, 'EPI_LONG': 10}
    k4, _ = N.chips_adj(rows, sorted({a for f in F2.values() for a in f} | {'VOO'}))
    vt = N.variants(F2, rows, chains, k4)
    ch_jpy, _ = U.jpy_chains(chains)
    tab2 = U.measure(F2, rows, chains, mega=mega)
    tabj = U.measure(F2, rows, ch_jpy, mega=mega)
    vtj = N.variants(F2, rows, ch_jpy, k4)
    frames = {'USD・崩れあり（主）': (vt, UC.W_CRASH), 'USD・ドットコム級なし': (vt, UC.W_DC), '円・崩れあり': (vtj, UC.W_CRASH)}
    names = sorted({c for f in F2.values() for c in f})
    ms = [m for m in full if all(m in ch_jpy[c] for c in names)]
    Sx = {nm: DG.series(f, ch_jpy, ms) for nm, f in F2.items()}
    out = {}
    for nm, f in F2.items():
        d = dict(形=f, USD=show(tab2[W][nm]), 円の最大下落=round(tabj[W][nm]['最大下落'], 1))
        if nm != 'B':
            d['判定（相手は B）'] = {fn: N.judge(v, wn, nm, 'B')['まとめ'] for fn, (v, wn) in frames.items()}
        for n in (120, 240):
            mu = [DG.dca(Sx[nm][i:i + n]) for i in range(len(ms) - n + 1)]
            mb = [DG.dca(Sx['B'][i:i + n]) for i in range(len(ms) - n + 1)]
            d[f'積立{n // 12}年'] = dict(年率の中央=round(100 * DG.irr(sorted(mu)[len(mu) // 2], n), 2), 年率の最悪=round(100 * DG.irr(min(mu), n), 2),
                                    Bを上回った割合=round(sum(x > y for x, y in zip(mu, mb)) / len(mu), 2))
        s = dict(zip(ms, Sx[nm]))
        d['暴落の局面（円）'] = {k: round(100 * (math.prod(1 + s[m] for m in ms if a <= m <= bb) - 1), 1) for k, (a, bb) in CRASH.items()}
        out[nm] = d
    epi = M.yahoo('EPI')
    fx, _ = U.fred_monthly_last('DEXJPUS')
    mm = [m for m in sorted(epi) if m >= 200803 and m in fx and U.months_add(m, -1) in fx]
    ej = {m: (1 + epi[m]) * fx[m] / fx[U.months_add(m, -1)] - 1 for m in mm}
    def st(sr, ks):
        g = math.prod(1 + sr[k] for k in ks) ** (12 / len(ks)) - 1
        v = pk = 1.0; dd = 0.0
        for k in ks:
            v *= 1 + sr[k]; pk = max(pk, v); dd = min(dd, v / pk - 1)
        return dict(年率=round(100 * g, 2), 最大下落=round(100 * dd, 1))
    ks = [m for m in mm if m in ch_jpy['VEA'] and m in ch_jpy['QQQM']]
    qa = [ch_jpy['QQQM'][k] for k in ks]; ea = [ej[k] for k in ks]
    import statistics as STT
    india = dict(期間=f'{ks[0]}〜{ks[-1]}', EPI=st(ej, ks), VEA=st(ch_jpy['VEA'], ks), QQQM=st(ch_jpy['QQQM'], ks),
                 NASDAQ100との相関=round(STT.correlation(qa, ea), 2), VEAとの相関=round(STT.correlation([ch_jpy['VEA'][k] for k in ks], ea), 2),
                 暦年={y: round(100 * (math.prod(1 + ej[m] for m in ks if m // 100 == y) - 1), 1) for y in range(2009, 2026)})
    res = dict(形の数=len(F), B=show(b), 候補に残った数=len(keep), 上位20=[dict(形=nm, **show(tab[W][nm])) for nm in keep[:20]],
               確かめ=out, インドEPIの本物の記録_円=india, 秒=round(time.time() - t0))
    json.dump(dict(generated=datetime.date.today().isoformat(), tool='night/addetf2_1230_check.py', **res), open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str)[:3000])


if __name__ == '__main__':
    main()
