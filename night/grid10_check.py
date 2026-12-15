#!/usr/bin/env python3
"""night/grid10_check.py — 案「NASDAQ100 45 / SMH 15 / MISL 15 / FBT 15 / GRID 10」を今の main（50/25/MISL15/FBT10）と比べる（2026-12-14・参考・配分は不変）
ユーザー「NASDAQ45SMH15MISL15FBT15GRID10は？」。GRID の 2009-11 以前は gridnasa_check と同じ bestpf_ext の代理（門を通らない・名指し）・100年の代用も同じ業種の重み。★misl15fbt15_check.py ←shld10_check.py（←ndx50smh25_check.py） を写して形と回帰の参照だけ替えた（AVUV・VIG の行の作り方は写したまま・形には使わない）。
SHLD の 2023-09 以前は unx_assets の ITA の系列（門を通らない代わり＝出力で名指し）。100年の代用も Aero＋Guns。
旧の頭注:

★vig20_check.py を写して形と回帰②の参照だけ替えた（VIG のつなぎ・判定の決まりは同じ）。

ユーザー「50/25/MISL15/FBT10/」。AVUV 10 を NASDAQ100 5 と SMH 5 へ。参考に同日の noavuv_check の A〜D を並べる。★vig20b_check.py を写して形だけ替えた（VIG の行は参考に残す）。
★avuv_to_vug_check.py を写して形だけ替えた（VIG の 2006-05 以前のつなぎ・回帰の検査・判定の決まりは同じ）。
  参考に同日の AVUV→VIG（50/15/15/10/VIG10）を並べる（判定には使わない）。VIG は100年の写しが無い＝100年の物差しは測らない。
★形・物差し・判定の決まりはこの頭に書いたとおりで、結果を見る前にこのファイルをコミットする。
使い方: python3 night/grid10_check.py → out/grid10_check.json
"""
import csv, datetime, json, os, subprocess, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'grid10_check.json')
NOW = {'QQQM': 50, 'SMH': 25, 'MISL': 15, 'FBT': 10}
CUR, NEW = '今（main）', '案（45/15/MISL15/FBT15/GRID10）'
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
    # GRID のつなぎ（gridnasa_check と同じ）
    import bestpf_ext as X
    doc_x = X.rank_result()['doc']
    gsc = doc_x['new_assets']['GRID']['splice_check']
    gw = doc_x['GRID_detail']['proxy_industry_weights']
    gpx, _, _ = X.build_proxies(X.av_profiles(), gw)
    gprox = gpx['BESTPF_PX_GRID']
    greal = M.yahoo('GRID')
    ga0, gb0 = (int(x) for x in gsc['overlap'].split('〜'))
    gov = [m for m in sorted(greal) if ga0 <= m <= gb0 and m in gprox]
    gcorr = M.corr([greal[m] for m in gov], [gprox[m] for m in gov])
    if abs(gcorr - gsc['corr']) > 0.0005:
        raise SystemExit('GRID の代理が記録と合わない')
    gfirst = min(chains['GRID'])
    gm = {m: v for m, v in gprox.items() if m < gfirst}
    gm.update(chains['GRID'])
    chains['GRID'] = gm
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

    F = {CUR: dict(NOW), NEW: {'QQQM': 45, 'SMH': 15, 'MISL': 15, 'FBT': 15, 'GRID': 10}, '参考（45/25/MISL15/FBT15）': {'QQQM': 45, 'SMH': 25, 'MISL': 15, 'FBT': 15}, '参考（45/15/MISL15/FBT15/QQQM+10）＝GRIDの代わりにNASDAQ100': {'QQQM': 55, 'SMH': 15, 'MISL': 15, 'FBT': 15}, '参考（45/20/MISL15/FBT15/GRID5）': {'QQQM': 45, 'SMH': 20, 'MISL': 15, 'FBT': 15, 'GRID': 5}, '参考D（VBR5→AVUV5）': {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'AVUV': 5}}
    assets = sorted({a for f in F.values() for a in f} | {'VOO'})
    mega = U.mega_map(rows, assets)
    tab = U.measure(F, rows, chains, mega=mega)
    W, WD = UC.W_CRASH, UC.W_DC
    fe0 = json.load(open(os.path.join(BASE, 'out', 'ndx50smh25_check.json')))['物差し']['案（50/25/MISL15/FBT10）']['USD']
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
    doc = dict(generated=datetime.date.today().isoformat(), tool='night/grid10_check.py', 形=F,
               回帰={'① VBR を R.main で作り直して一致': dict(ok=ok1, 差=reg1), '② 今が form_eval の今の main と一致': dict(ok=ok2, 値=reg2),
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
    import future30 as F30
    _, fret, *_ = F30.load()
    gpart = {}
    for m in sorted(C['mkt']):
        num = den = 0.0
        for k, w in gw.items():
            r = (fret.get(k) or {}).get(m)
            if r is None:
                continue
            num += w * r; den += w
        if den > 0:
            gpart[m] = num / den
    C['parts']['GRID'] = gpart
    U.MONTHLY_OK.add('GRID')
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
    json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(doc['判定'], ensure_ascii=False, indent=1, default=str)[:4000])


if __name__ == '__main__':
    main()
