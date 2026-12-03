#!/usr/bin/env python3
"""night/ndx45_fbt10_check.py — 案「NASDAQ100 45 / SMH 20 / MISL 15 / AVUV 10 / FBT 10」を今の main（50/20/MISL15/AVUV10/FBT5）と比べる（2026-12-03・参考・配分は変えない）を今の main と比べる（2026-12-02・参考・配分は変えない）

ユーザー「NASDAQ100 45 / SMH 20 / MISL 15 / AVUV 10 / FBT 10」
★alloc_1202_check.py を写して形だけ替えた。今＝2026-12-02 に main へ入れた形。回帰②は「今」が out/ndx45_fbt10_check.json の『新』と一致（±0.051）に読み替える。MISL は alloc_1022b_check と同じく unx_assets.add_extra で足す（2022-10 以前は ITA の系列−経費率の差/12・100年の代用は ITA の写し）。全世界株式は VT の行（unx_assets.build・器は VT〔楽天のつみたて枠なら eMAXIS Slim 全世界株式＝同じ指数の型〕）で代える。
  VT には100年の代用の写しが無い＝100年の物差しと保険の3条件の(3)は測れない（None と出し、判定は主の枠の judge のまとめだけ）。
  SCHD_R は足さない。以下の頭注は元の道具の文（SCHD の部分は読み替え）。
★形・物差し・判定の決まりはこの頭に書いたとおりで、結果を見る前にこのファイルをコミットする。
形（ETF 側の%）: 今＝origin/main（NASDAQ100 50 / SMH 20 / ITA 15 / XLV 10 / VBR 5・違えば止まる）／
  案＝NASDAQ100 50 / SMH 20 / ITA 15 / SCHD_R 5 / AVUV 10（XLV 10 を外し、VBR 5 を AVUV 10 に）／
  参考（判定に使わない）＝ 案A: 今の VBR 5 → AVUV 5（avuv_swap_check の案）・案B: XLV 10 → SCHD_R 5 + VBR 5（SCHD の分だけ）・案C: XLV 10 → AVUV 10（VBR 5 は AVUV へ＝SCHD なし）。
行の作り方: avuv_swap_check（AVUV＝2019-09 以前は同じ4本の代わりから相関の最も高いもの）と morefunds（SCHD_R＝楽天・シュワブ〔資産成長型〕・
  実質 0.1238%＋米国源泉10%×配当利回り・2011-10 以前は VEIPX か French の D/P 上位30% の相関の高いほう・B の型は VYM・C は JPM の DIV）の
  足し方をそのまま一度の R.main(write=False) で（R の25本＋AVUV＋SCHD_R）。行は unx_assets.build の行に差し込む。
物差し: unx_assets.measure（USD・崩れあり＝主／USD・ドットコム級なし／円）・ndx_swap_check.variants の感度5本・judge・
  unx_final.conds の保険の3条件・100年の代用（AVUV と VBR＝French の SMALL HiBM／SCHD_R＝French の D/P 上位30%〔時価加重〕を century_parts に足す）。
判定（主の枠の judge のまとめ・相手は今）: 堅い価値あり → 「案のほうが良い」／前提しだい → 「好みの差（前提しだい）」／堅い価値なし〜小さい → 「今のまま」。
  確かめの2つの枠のまとめも並べる。参考の3案も同じ判定を並べる（どこが効いているかの分解・判定に使わない）。
併せて出す（判定に使わない）: 本物の記録だけの窓（2019-10〜2026-09・ドル・配当込み・毎月組み直し）。
回帰の検査: ① R.main で作った VBR が unx の VBR と 1e-12 以内 ② 今が out/form_eval_vtv10b_1202.json の今の main と表示の桁で一致（±0.051）
  ③ 感度の主が measure と 1e-9 以内（USD・円）④ AVUV の行が out/avuv_swap_check.json の案と同じ値（P15π・平均 ±0.051）を出す。外れれば止める。
使い方: python3 night/schd_avuv_check.py → out/ndx45_fbt10_check.json
"""
import csv, datetime, json, os, subprocess, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'ndx45_fbt10_check.json')
NOW = {'QQQM': 50, 'SMH': 20, 'MISL': 15, 'AVUV': 10, 'FBT': 5}
CUR, NEW = '今（main）', '案（45/20/MISL15/AVUV10/FBT10）'
REF = {'参考A（NDX の5を FBT でなく AVUV へ・45/20/MISL15/AVUV15/FBT5）': {'QQQM': 45, 'SMH': 20, 'MISL': 15, 'AVUV': 15, 'FBT': 5},
       '参考B（前の main 50/20/ITA15/XLV10/VBR5）': {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'VBR': 5}}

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
    prof = json.load(open(AS.AV_PROFILE))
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
        with X.sec_env():
            ext = R.main(write=False)
    finally:
        R.C, R.DATA = oc, od
    rowsR, chainsR = ext['rows'], ext['chains']
    reg1 = {k: abs(rows['VBR'][k] - rowsR['VBR'][k]) for k in ('A1', 'A2', 'B', 'C', 'A1_gross')}
    ok1 = max(reg1.values()) <= 1e-12 and chainsR['VBR'] == chains['VBR']
    for c in ('AVUV',):
        rows[c], chains[c] = dict(rowsR[c]), dict(chainsR[c])

    F = {CUR: dict(NOW), NEW: {'QQQM': 45, 'SMH': 20, 'MISL': 15, 'AVUV': 10, 'FBT': 10}, **REF, '参考D（VBR5→AVUV5）': {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'AVUV': 5}}
    assets = sorted({a for f in F.values() for a in f} | {'VOO'})
    mega = U.mega_map(rows, assets)
    tab = U.measure(F, rows, chains, mega=mega)
    W, WD = UC.W_CRASH, UC.W_DC
    fe0 = json.load(open(os.path.join(BASE, 'out', 'alloc_1202_check.json')))['物差し']['新（50/20/MISL15/AVUV10/FBT5）']['USD']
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
    doc = dict(generated=datetime.date.today().isoformat(), tool='night/ndx45_fbt10_check.py', 形=F,
               回帰={'① VBR を R.main で作り直して一致': dict(ok=ok1, 差=reg1), '② 今が form_eval の今の main と一致': dict(ok=ok2, 値=reg2),
                   '③ 感度の主と measure（USD）': {k: v for k, v in reg3.items() if k != 'rows'},
                   '④ AVUV の行が avuv_swap_check と一致': dict(ok=ok4, 値=reg4),
                   '⑤ 感度の主と measure（円）': {k: v for k, v in reg5.items() if k != 'rows'}},
               代わり=dict(AVUV=dict(選んだ=best, 相関={k: round(v, 4) for k, v in raw.items()})))
    if not (ok1 and ok2 and ok4 and reg3['ok'] and reg5['ok']):
        doc['判定'] = '回帰の検査に失敗＝止めた'
        json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
        raise SystemExit('回帰の検査に失敗')
    C = U.century_parts()
    C['parts'].setdefault('MISL', C['parts']['ITA'])
    sv = AC.french_small_hibm(M, 0.0)
    C['parts']['AVUV'] = sv
    C['parts']['VBR'] = sv
    U.MONTHLY_OK.update({'AVUV', 'VBR'})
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
