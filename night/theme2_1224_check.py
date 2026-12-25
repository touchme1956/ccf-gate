"""night/theme2_1224_check.py — テーマを2本に絞る形を幅広く探す（2026-12-24・参考・比べだけ）
ユーザー「テーマを2つに絞って」（前の問い「テーマETFを1つに絞る形にしたい」→「もっと幅広く探して」・theme1d と同じ物差しと選び方）。
形＝NASDAQ100（QQQM・40〜70）＋テーマ2本（SMH・FBT・MISL・ITA・XLV から2本・各10〜30）＋テーマでない本を最大2本（各5〜25）。
テーマでない本の候補（物差しに行のある本ぜんぶ・金・国債・銀は方針で外す）:
  AVUV・VBR・IJR・VTV・VUG・VOO・VT・VEA・VWO・EPI（EPI_LONG）・TOPIX・MOAT・VIG・QUAL・MTUM・DEM・PXF・EWY
  （QUAL・MTUM・AVUV は楽天の一覧に無い＝参考）。5%刻み・合計100。
ふるい: best15_check.Fast（unx_assets.measure と同じ式の行列版・自己検問で一致を確かめる）で全形を測り、
選び方（回す前に固定）: 守りの線＝最大下落（USD・崩れあり）≥ 今の main −3pt（−69.0%）。
  ①全体の上位10＝線を通る形のうち期待の年率（π加重の平均）の順（同点は年15%以上の確率）・テーマの組ごとの最良も並べる
  ②①と テーマの組ごとの最良を unx_assets.measure・感度5本・3つの枠で今の main と判定する。答え＝①の1位。
"""
import csv, datetime, json, os, subprocess, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'theme2_1224_check.json')
NOW = {'QQQM': 45, 'SMH': 20, 'MISL': 15, 'AVUV': 10, 'FBT': 10}
CUR, NEW = '今（main）', 'SMH を残す（60/25/AVUV15）'
NEW2 = '参考（AVUV10→VIG10）'
VIG_LAST = 200605
REF = {'参考（50/20/MISL15/AVUV5/FBT10）': {'QQQM': 50, 'SMH': 20, 'MISL': 15, 'AVUV': 5, 'FBT': 10}}

import avuv_check as AC      # noqa: E402
import avuv_swap_check as AS  # noqa: E402


def check_now():
    t = json.loads(subprocess.check_output(['git', 'show', 'origin/main:portfolio.json'], cwd=BASE))['target']
    w = {('QQQM' if k == 'IFREE-NDX' else k): v for k, v in t['ami_weights'].items() if v}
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

    import itertools
    import numpy as np
    import best15_check as B15
    TH = ['SMH', 'FBT', 'MISL', 'ITA', 'XLV']
    NT = ['AVUV', 'VBR', 'IJR', 'VTV', 'VUG', 'VOO', 'VT', 'VEA', 'VWO', 'EPI_LONG', 'TOPIX', 'MOAT', 'VIG', 'QUAL', 'MTUM', 'DEM', 'PXF', 'EWY']
    POOL = ['QQQM'] + TH + NT
    for c in POOL:
        assert c in rows and c in chains, c
    fast = B15.Fast(U, rows, chains, POOL)
    ix = {c: i for i, c in enumerate(POOL)}
    forms = []
    for t1, t2 in itertools.combinations(TH, 2):
        for w1 in range(10, 35, 5):
            for w2 in range(10, 35, 5):
                base = 100 - w1 - w2
                forms.append({'QQQM': base, t1: w1, t2: w2})
                for x in NT:
                    for xw in range(5, 30, 5):
                        forms.append({'QQQM': base - xw, t1: w1, t2: w2, x: xw})
                for x, y in itertools.combinations(NT, 2):
                    for xw in range(5, 30, 5):
                        for yw in range(5, 30, 5):
                            if base - xw - yw >= 40:
                                forms.append({'QQQM': base - xw - yw, t1: w1, t2: w2, x: xw, y: yw})
    forms = [f for f in forms if 40 <= f['QQQM'] <= 70]
    Wm = np.zeros((len(forms), len(POOL)))
    for i, f in enumerate(forms):
        for c, w in f.items():
            Wm[i, ix[c]] = w
    ev = fast.eval(Wm)
    def nm_of(f):
        return '/'.join(f'{c}{w}' if c != 'QQQM' else f'{w}' for c, w in sorted(f.items(), key=lambda kv: (kv[0] != 'QQQM', kv[0] not in TH, -kv[1], kv[0])))
    F = {CUR: dict(NOW), '参考D（VBR5→AVUV5）': {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'AVUV': 5}}
    tab0 = U.measure(F, rows, chains, mega=U.mega_map(rows, sorted({a for f in F.values() for a in f} | {'VOO'})))[UC.W_CRASH]
    mdd0 = tab0[CUR]['最大下落']
    ev0 = fast.eval(np.array([[NOW.get(c, 0) for c in POOL]], dtype=float))
    selfchk = dict(平均=(round(float(ev0['mean_pi'][0]) * 100, 3), round(tab0[CUR]['π加重の平均の年率'], 3)), P15=(round(float(ev0['P15'][0]) * 100, 2), round(tab0[CUR]['P15π'], 2)),
                   最大下落=(round(float(ev0['mdd'][0]) * 100, 2), round(tab0[CUR]['最大下落'], 2)))
    print('自己検問', selfchk)
    if not all(abs(x - y) <= 0.06 for x, y in selfchk.values()):
        raise SystemExit(f'Fast と measure が合わない: {selfchk}')
    mean = ev['mean_pi'] * 100; p15 = ev['P15'] * 100; mdd = ev['mdd'] * 100
    okl = (mdd >= mdd0 - 3.0) & np.isfinite(p15)
    idx = [i for i in np.lexsort((-np.nan_to_num(p15), -mean)) if okl[i]]
    top = [forms[i] for i in idx[:10]]
    bth = {}
    for i in idx:
        th = '+'.join(c for c in TH if c in forms[i])
        bth.setdefault(th, forms[i])
    G = {nm_of(f): f for f in top + list(bth.values())}
    best = {nm: ((round(float(mean[forms.index(f)]), 3),), nm) for nm, f in G.items()}
    grid_doc = dict(形の数=len(forms), 線を通る=int(okl.sum()), 自己検問=selfchk,
                    上位30=[dict(形=nm_of(forms[i]), 平均=round(float(mean[i]), 3), P15=round(float(p15[i]), 2), P5=round(float(ev['P5'][i] * 100), 2), 最大下落=round(float(mdd[i]), 1), 過去20=round(float(ev['past20'][i] * 100), 1)) for i in idx[:30]],
                    テーマの組ごとの最良={th: nm_of(f) for th, f in bth.items()})
    for nm, f in G.items():
        F[nm] = f
    order = list(G)
    THEMES = TH
    ANSWER = nm_of(top[0]) if top else None
    NEW = ANSWER
    assets = sorted({a for f in F.values() for a in f} | {'VOO'})
    assert NEW, '線を通る形が無い'
    mega = U.mega_map(rows, assets)
    tab = U.measure(F, rows, chains, mega=mega)
    W, WD = UC.W_CRASH, UC.W_DC
    fe0 = json.load(open(os.path.join(BASE, 'out', 'alloc_1216b_check.json')))['物差し']['参考（12-07 45/20/MISL15/AVUV10/FBT10）']['USD']
    fe = {'②年15%以上の確率': fe0['P15π'], '①期待の年率': fe0['π加重の平均の年率'], '④最大下落': fe0['最大下落']}
    a = tab[W][CUR]
    reg2 = dict(P15=(round(a['P15π'], 2), fe['②年15%以上の確率']), 平均=(round(a['π加重の平均の年率'], 2), fe['①期待の年率']),
                最大下落=(round(a['最大下落'], 1), fe['④最大下落']))
    ok2 = all(abs(x - y) <= 0.051 for x, y in reg2.values())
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
    doc = dict(generated=datetime.date.today().isoformat(), tool='night/theme2_1224_check.py', 形=F,
               回帰={'① VBR を R.main で作り直して一致': dict(ok=ok1, 差=reg1), '② 今が alloc_1216b_check の参考（12-07＝今の main）と一致': dict(ok=ok2, 値=reg2),
                   '③ 感度の主と measure（USD）': {k: v for k, v in reg3.items() if k != 'rows'},
                   '④ AVUV の行が avuv_swap_check と一致': dict(ok=ok4, 値=reg4),
                   '⑤ 感度の主と measure（円）': {k: v for k, v in reg5.items() if k != 'rows'}},
               代わり=dict(AVUV=dict(選んだ=best, 相関={k: round(v, 4) for k, v in raw.items()}), VIG=dict(選んだ=vbest, 相関={k: round(v, 4) for k, v in vig_corr.items()})))
    if not (ok1 and ok2 and ok4 and reg3['ok'] and reg5['ok']):
        doc['判定'] = '回帰の検査に失敗＝止めた'
        json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
        raise SystemExit('回帰の検査に失敗')
    import best15_check as B15
    C = B15.century_extend(U)
    C['parts'].setdefault('MISL', C['parts']['ITA'])
    sv = AC.french_small_hibm(M, 0.0)
    C['parts']['AVUV'] = sv
    C['parts']['VBR'] = sv
    C['parts']['VUG'] = dict(M.french_series('6_Portfolios_2x3', want='Average Value Weighted Returns')['BIG LoBM'])
    U.MONTHLY_OK.update({'AVUV', 'VBR', 'VUG', 'MISL'})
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
    doc.update(総当たり=dict(最大下落の線=round(mdd0 - 3.0, 1), 総当たり=grid_doc, 答え=ANSWER),
               判定=dict(決まり=verdict, 主のまとめ=m,
                       形ごと={nm: dict(枠ごと={k: v['まとめ'] for k, v in jj.items()}, 主の感度=jj['USD・崩れあり（主）']['感度'], 保険の3条件=ins[nm])
                             for nm, jj in judg.items()}),
               物差し={nm: dict(USD=show(tab[W][nm]), 円=show(tabj[W][nm]), 百年=U.strip_century(cent[nm]) if cent[nm] else None) for nm in F},
               本物の記録_2019_10から=real, 秒=round(time.time() - t0, 1))
    json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(doc['判定'], ensure_ascii=False, indent=1, default=str)[:4000])


if __name__ == '__main__':
    main()
