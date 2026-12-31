"""night/xle10_1231_check.py — AVUV（楽天で買えない）の10をエネルギー XLE にする形を VBR・MISL20・VTV と並べる（2026-12-31・参考・ユーザー「エネルギーに置き換えるのは？」）
楽天・全世界株式（除く米国）は VEA 7.5 ＋ VWO 2.5 で写す。形は回す前に固定（下の F）。
物差しは world_1230_check と同じ（いつもの物差し・判定〔今の main と比べる〕・100年の局面・未来の筋書き・円の転がる積立）。
"""
import csv, datetime, json, os, subprocess, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'xle10_1231_check.json')
NOW = {'QQQM': 40, 'SMH': 20, 'MISL': 10, 'FBT': 10, 'AVUV': 10, 'VEA': 7.5, 'VWO': 2.5}
CUR, NEW = '今（main・AVUV10）', 'X XLE10（40/20/MISL10/FBT10/XLE10/除く米国10）'
NEW2 = '参考（AVUV10→VIG10）'
VIG_LAST = 200605
REF = {'参考（50/20/MISL15/AVUV5/FBT10）': {'QQQM': 50, 'SMH': 20, 'MISL': 15, 'AVUV': 5, 'FBT': 10}}

import avuv_check as AC      # noqa: E402
import avuv_swap_check as AS  # noqa: E402


def check_now():
    t = json.loads(subprocess.check_output(['git', 'show', 'origin/main:portfolio.json'], cwd=BASE))['target']
    w = {('QQQM' if k == 'IFREE-NDX' else k): v for k, v in t['ami_weights'].items() if v}
    if 'RAKUTEN-EXUS' in w:
        x = w.pop('RAKUTEN-EXUS'); w['VEA'] = x * 0.75; w['VWO'] = x * 0.25
    if w != NOW:
        raise SystemExit(f'今の形が origin/main と違う: {w}')


def main():
    import mw_common as M
    import etf_forward_rank as R
    import bestpf_ext as X
    import unx_assets as U
    import upside_check as UC
    import ndx_swap_check as N
    import morefunds as MF
    from unx_final import conds
    t0 = time.time()
    check_now()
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

    EX = {'VEA': 7.5, 'VWO': 2.5}
    EX = {'VEA': 7.5, 'VWO': 2.5}
    F = {CUR: dict(NOW), NEW: {'QQQM': 40, 'SMH': 20, 'MISL': 10, 'FBT': 10, 'XLE': 10, **EX},
         'X5 XLE5・VBR5（40/20/MISL10/FBT10/XLE5/VBR5/除く米国10）': {'QQQM': 40, 'SMH': 20, 'MISL': 10, 'FBT': 10, 'XLE': 5, 'VBR': 5, **EX},
         'V VTV10（40/20/MISL10/FBT10/VTV10/除く米国10）': {'QQQM': 40, 'SMH': 20, 'MISL': 10, 'FBT': 10, 'VTV': 10, **EX},
         '参考 ITA 版 XLE10（40/20/ITA10/FBT10/XLE10）': {'QQQM': 40, 'SMH': 20, 'ITA': 10, 'FBT': 10, 'XLE': 10, **EX},
         'A VBR10（40/20/MISL10/FBT10/VBR10/除く米国10）': {'QQQM': 40, 'SMH': 20, 'MISL': 10, 'FBT': 10, 'VBR': 10, **EX},
         'D MISL20（40/20/MISL20/FBT10/除く米国10）': {'QQQM': 40, 'SMH': 20, 'MISL': 20, 'FBT': 10, **EX},
         '参考 ITA 版 VTV10（40/20/ITA10/FBT10/VTV10）': {'QQQM': 40, 'SMH': 20, 'ITA': 10, 'FBT': 10, 'VTV': 10, **EX},
         '参考 ITA 版 VBR10（40/20/ITA10/FBT10/VBR10）': {'QQQM': 40, 'SMH': 20, 'ITA': 10, 'FBT': 10, 'VBR': 10, **EX},
         '参考 今の ITA 版（40/20/ITA10/FBT10/AVUV10）': {'QQQM': 40, 'SMH': 20, 'ITA': 10, 'FBT': 10, 'AVUV': 10, **EX},
         '参考D（VBR5→AVUV5）': {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'AVUV': 5}}
    assets = sorted({a for f in F.values() for a in f} | {'VOO'})
    mega = U.mega_map(rows, assets)
    tab = U.measure(F, rows, chains, mega=mega)
    W, WD = UC.W_CRASH, UC.W_DC
    prev = json.load(open(os.path.join(BASE, 'out', 'xle0_1231_check.json')))['物差し']
    reg2 = {}
    for mine, theirs in (('参考 今の ITA 版（40/20/ITA10/FBT10/AVUV10）', '参考 案の ITA 版（40/20/ITA10/FBT10/AVUV10）'), (CUR, '案（40/20/MISL10/FBT10/AVUV10/除く米国10）')):
        a, e = tab[W][mine], prev[theirs]['USD']
        reg2[mine] = dict(P15=(round(a['P15π'], 2), e['P15π']), 平均=(round(a['π加重の平均の年率'], 2), e['π加重の平均の年率']),
                          最大下落=(round(a['最大下落'], 1), e['最大下落']))
    ok2 = all(abs(x - y) <= 0.051 for d in reg2.values() for x, y in d.values())
    av = json.load(open(os.path.join(BASE, 'out', 'avuv_swap_check.json')))['物差し']['案（AVUV 5）']['USD']
    b = tab[W]['参考D（VBR5→AVUV5）']
    reg4 = dict(P15=(b['P15π'], av['P15π']), 平均=(b['π加重の平均の年率'], av['π加重の平均の年率']))
    ok4 = all(abs(x - y) <= 0.051 for x, y in reg4.values())
    k4, _ = N.chips_adj(rows, assets)
    vt = N.variants(F, rows, chains, k4)
    reg3 = N.regress_variants(vt, tab)
    ch_jpy, _ = U.jpy_chains(chains)
    tabj = U.measure(F, rows, ch_jpy, mega=mega)
    vtj = N.variants(F, rows, ch_jpy, k4)
    reg5 = N.regress_variants(vtj, tabj)
    doc = dict(generated=datetime.date.today().isoformat(), tool='night/xle10_1231_check.py', 形=F,
               回帰={'① VBR を R.main で作り直して一致': dict(ok=ok1, 差=reg1), '② 今と ITA 版が xle0_1231_check と一致': dict(ok=ok2, 値=reg2),
                   '③ 感度の主と measure（USD）': {k: v for k, v in reg3.items() if k != 'rows'},
                   '④ AVUV の行が avuv_swap_check と一致': dict(ok=ok4, 値=reg4),
                   '⑤ 感度の主と measure（円）': {k: v for k, v in reg5.items() if k != 'rows'}},
               代わり=dict(AVUV=dict(選んだ=best, 相関={k: round(v, 4) for k, v in raw.items()}), VIG=dict(選んだ=vbest, 相関={k: round(v, 4) for k, v in vig_corr.items()})))
    if not (ok1 and ok2 and ok4 and reg3['ok'] and reg5['ok']):
        doc['判定'] = '回帰の検査に失敗＝止めた'
        json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
        raise SystemExit('回帰の検査に失敗')
    C = U.century_parts()
    C['parts'].setdefault('MISL', C['parts']['ITA'])
    sv = AC.french_small_hibm(M, 0.0)
    C['parts']['AVUV'] = sv
    C['parts']['VBR'] = sv
    C['parts']['VUG'] = dict(M.french_series('6_Portfolios_2x3', want='Average Value Weighted Returns')['BIG LoBM'])
    U.MONTHLY_OK.update({'AVUV', 'VBR', 'VUG'})
    cc, _, _ = U.castle_copy()
    cent = {nm: U.century_monthly(U.whole(f, cc)) for nm, f in F.items()}
    frames = {'USD・崩れあり（主）': (vt, W), 'USD・ドットコム級なし': (vt, WD), '円・崩れあり': (vtj, W)}
    judg = {nm: {fn: N.judge(v, wn, nm, CUR) for fn, (v, wn) in frames.items()} for nm in F if nm != CUR}
    ins = {nm: (conds(tab, nm, CUR, cent[nm], cent[CUR]) if cent[nm] else None) for nm in F if nm != CUR}
    m = judg[NEW]['USD・崩れあり（主）']['まとめ']
    verdict = {'堅い価値あり': '案のほうが良い', '前提しだい': '好みの差（前提しだい）'}.get(m, '今のまま')

    def show(r):
        return {k: r[k] for k in ('P15π', 'P15π（A2を外す）', 'P5π（5%未満）', '最悪の世界', 'π加重の平均の年率', 'ぶれ', '最大下落',
                                  '過去の転がる20年で15%以上', '世界ごとの年率')}
    ms = R.months(*OVL)
    real = {}
    for nm, f in F.items():
        tot = sum(f.values())
        s = {k: sum(f[c] / tot * chains[c][k] for c in f) for k in ms}
        real[nm] = AC.stats(s, ms)
    doc.update(判定=dict(決まり=verdict, 主のまとめ=m,
                       形ごと={nm: dict(枠ごと={k: v['まとめ'] for k, v in jj.items()}, 主の感度=jj['USD・崩れあり（主）']['感度'], 保険の3条件=ins[nm])
                             for nm, jj in judg.items()}),
               物差し={nm: dict(USD=show(tab[W][nm]), 円=show(tabj[W][nm]), 百年=U.strip_century(cent[nm]) if cent[nm] else None) for nm in F},
               本物の記録_2019_10から=real, 秒=round(time.time() - t0, 1))
    import unstable_money as UM
    A, infl, years, _src = UM.load()
    nm_ = list(A)
    RR = np.array([(1 + A[k]) / (1 + infl) - 1 for k in nm_])
    masks = {k: np.array([a <= y <= b for y in years]) for k, (a, b) in UM.REG.items()}
    masks['L5 物価上昇率5%以上の年'] = infl >= 0.05
    geo = lambda r, mk: float(np.exp(np.log1p(r[mk]).mean()) - 1)
    reg_t = {}
    for nm, f in F.items():
        g = {('VOO' if c in ('VT', 'VEA', 'VWO') else c): 0 for c in f}
        for c, v in f.items():
            g['VOO' if c in ('VT', 'VEA', 'VWO') else c] += v
        w = np.array([g.get(k, 0) / sum(g.values()) for k in nm_])
        r = w @ RR
        d = {k: round(100 * geo(r, mk), 2) for k, mk in masks.items()}
        d['いちばん悪い局面'] = min(d.values())
        d['全期間 1928〜2025'] = round(100 * geo(r, np.ones(len(years), bool)), 2)
        v = np.cumprod(1 + r); d['実質の最大下落（年次）'] = round(100 * float((v / np.maximum.accumulate(v) - 1).min()), 1)
        reg_t[nm] = d
    doc['百年の局面（実質年率・VT は米国株全体で代える）'] = reg_t
    import scenario_mix as SM
    Asm, infl2, years2, _s2, _sec = SM.load()
    cands = SM.CANDS
    R2 = np.array([(1 + Asm[c]) / (1 + infl2) - 1 for c in cands])
    yr = np.array(years2)
    scen = {}
    for nm, f in F.items():
        g = {}
        for c, v in f.items():
            if c == 'VT':
                g['VOO'] = g.get('VOO', 0) + 0.6 * v; g['VEA'] = g.get('VEA', 0) + 0.4 * v
            else:
                c2 = 'VEA' if c == 'VWO' else c
                g[c2] = g.get(c2, 0) + v
        if any(c not in cands for c in g):
            continue
        w = np.array([g.get(c, 0) / sum(g.values()) for c in cands])
        r = w @ R2
        d = {}
        for k, (ws, p) in SM.SCN.items():
            m = np.zeros(len(yr), bool)
            for a1, b1 in ws:
                m |= (yr >= a1) & (yr <= b1)
            x = r[m]; x = x[~np.isnan(x)]
            d[k] = round(100 * float(np.expm1(np.log1p(x).mean())), 2)
        d['重み付きの平均'] = round(100 * float(np.expm1(sum(p * np.log1p(d[k] / 100) for k, (_, p) in SM.SCN.items()))), 2)
        scen[nm] = d
    doc['未来の筋書き（scenario_mix・VWO は VEA で代える・VT は米国60/米国外40）'] = scen
    import deep_g4_check as DG
    ch_jpy2, _ = U.jpy_chains(chains)
    names = sorted({c for f in F.values() for c in f})
    ms2 = [m for m in R.months(200009, 202609) if all(m in ch_jpy2.get(c, {}) for c in names)]
    Sx = {nm: DG.series(f, ch_jpy2, ms2) for nm, f in F.items()}
    roll = {}
    for n in (120, 240):
        mult = {nm: [DG.dca(Sx[nm][i:i + n]) for i in range(len(ms2) - n + 1)] for nm in F}
        roll[f'{n // 12}年'] = {nm: dict(年率の中央=round(100 * DG.irr(sorted(v)[len(v) // 2], n), 2), 年率の最悪=round(100 * DG.irr(min(v), n), 2),
                                        今を上回った割合=round(sum(x > y for x, y in zip(v, mult[CUR])) / len(v), 2)) for nm, v in mult.items()}
    doc['転がる積立（円・' + str(ms2[0]) + '〜）'] = roll
    US = {'QQQM': .97, 'SMH': .79, 'ITA': 1, 'FBT': 1, 'XLE': 1, 'AVUV': 1, 'VEA': 0, 'VWO': 0, 'VT': .62, 'VOO': 1, 'XLV': 1, 'VBR': 1, 'MISL': 1, 'VTV': 1, 'XLE': 1}
    doc['米国の比重（概算）'] = {nm: round(sum(f[c] * US.get(c, 1) for c in f) / sum(f.values()) * 100, 1) for nm, f in F.items()}
    json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(doc['判定'], ensure_ascii=False, indent=1, default=str)[:4000])


if __name__ == '__main__':
    main()
