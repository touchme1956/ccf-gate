#!/usr/bin/env python3
"""night/avuv_swap_check.py — 今の main の VBR 5 を AVUV 5 に替えたら（2026-12-02・ユーザー「VBR5をAVUVに替えて測って」・参考・配分は変えない）

★形・物差し・判定の決まりはこの頭に書いたとおりで、結果を見る前にこのファイルをコミットする。
形（ETF 側の%）: 今＝origin/main の portfolio.json（NASDAQ100 50 / SMH 20 / ITA 15 / XLV 10 / VBR 5・違えば止まる）／案＝VBR 5 → AVUV 5。
AVUV の行: avuv_check.py（2026-10-16・事前登録 0709d1d5）と同じ作り方——etf_forward_rank の口に AVUV を足し、R の25本＋AVUV で
  R.main(write=False) を X.sec_env の中で回し、unx_assets.build の行と毎月の値に差し込む。2019-09 以前の代わりは同じ4本から
  AVUV の本物 2019-10〜2026-09 との相関が最も高いもの（0.90 未満なら止める）。中身は Alpha Vantage ETF_PROFILE（2026-11-27 更新）。
  世界B は VBR と同じ型の上乗せ（小型バリュー ×0.5）・C は JPM の USS・D は C で代える＝AVUV の『収益性の選別』の上乗せは物差しに入らない。
物差し: unx_assets.measure（USD・崩れあり＝主／USD・ドットコム級なし／円）・ndx_swap_check.variants の感度5本・judge のまとめ・
  unx_final.conds の保険の3条件・100年の代用（AVUV と VBR を同じ French の SMALL HiBM で写す＝100年では区別しない）。
判定（主の枠の judge のまとめ）: 堅い価値あり → 「替える根拠あり」／前提しだい → 「好みの差」／堅い価値なし〜小さい → 「替える根拠はデータに無い」。
  確かめの2つの枠のまとめも並べる（割れたら名指し）。
併せて出す（判定に使わない）: 本物の記録だけの窓（2019-10〜2026-09・ドル・配当込み・毎月組み直し）の今と案・AVUV 単体と VBR・
  経費率・楽天の一覧（2026-12-02 の写し）に AVUV があるか。
回帰の検査: ① R.main で作った VBR が unx の VBR と 1e-12 以内 ② 今の P15π・平均・最大下落が out/form_eval_vtv10b_1202.json の
  今の main と表示の桁で一致（±0.05・初版は小数2桁で、measure の P15π が小数1桁表示のため1回目は止まった） ③ 感度の主が measure と 1e-9 以内（USD・円）。外れれば止める。
使い方: python3 night/avuv_swap_check.py → out/avuv_swap_check.json
"""
import csv, datetime, json, math, os, sys, time, subprocess

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'avuv_swap_check.json')
CDIR = os.path.join(BASE, 'out', '_nx_cache', 'avuv')
AV_PROFILE = os.path.join(CDIR, 'AVUV_av_profile_20261202.json')
ETFD = os.path.join(CDIR, 'ETFD_20261202.csv')
NOW = {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'VBR': 5}
CUR, NEW = '今（VBR 5）', '案（AVUV 5）'

import avuv_check as AC  # noqa: E402  french_small_hibm・stats・PROXY_CANDS・OVL・SPLICE_LAST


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
    from unx_final import conds
    t0 = time.time()
    check_now()
    prof = json.load(open(AV_PROFILE))
    er = float(prof['net_expense_ratio'])
    rk = {r[1] for r in csv.reader(open(ETFD, encoding='utf-8-sig').read().splitlines()) if len(r) > 1}
    OVL = AC.OVL
    avuv = {m: v for m, v in M.yahoo('AVUV').items() if m <= OVL[1]}
    ks = [m for m in R.months(*OVL) if m in avuv]
    if len(ks) != len(R.months(*OVL)):
        raise SystemExit('AVUV の本物の月が欠けている')
    raw, pick = {}, {}
    for c in AC.PROXY_CANDS:
        p = AC.french_small_hibm(M, er) if c == 'FRENCH_SMALL_HIBM' else M.yahoo(c)
        kk = [m for m in ks if m in p]
        raw[c] = M.corr([avuv[m] for m in kk], [p[m] for m in kk])
        pick[c] = dict(相関=round(raw[c], 4), 主の窓を埋められる=all(m in p for m in R.months(200009, AC.SPLICE_LAST)))
    best = max([c for c in AC.PROXY_CANDS if pick[c]['主の窓を埋められる']], key=lambda c: (raw[c], c == 'DFSVX'))
    if raw[best] < 0.90:
        raise SystemExit('代わりの相関が 0.90 に届かない')
    res = U.build()
    rows, chains, rows0 = res['rows'], res['chains'], res['rows0']
    r25 = [c for c in rows0 if not rows0[c].get('r7_new')]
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
        meta = dict(R.C['AVUV'])
    finally:
        R.C, R.DATA = oc, od
    R.C['AVUV'] = meta
    rowsR, chainsR = ext['rows'], ext['chains']
    reg1 = {k: abs(rows['VBR'][k] - rowsR['VBR'][k]) for k in ('A1', 'A2', 'B', 'C', 'A1_gross')}
    ok1 = max(reg1.values()) <= 1e-12 and chainsR['VBR'] == chains['VBR']
    rows['AVUV'], chains['AVUV'] = dict(rowsR['AVUV']), dict(chainsR['AVUV'])

    F = {CUR: dict(NOW), NEW: {**{k: v for k, v in NOW.items() if k != 'VBR'}, 'AVUV': 5}}
    assets = sorted({a for f in F.values() for a in f} | {'VOO'})
    mega = U.mega_map(rows, assets)
    tab = U.measure(F, rows, chains, mega=mega)
    W, WD = UC.W_CRASH, UC.W_DC
    fe = json.load(open(os.path.join(BASE, 'out', 'form_eval_vtv10b_1202.json')))['形ごと']['今の main 50/20/15/XLV10/VBR5']['物差し13']['V1']
    a = tab[W][CUR]
    reg2 = dict(P15=(round(a['P15π'], 2), fe['②年15%以上の確率']), 平均=(round(a['π加重の平均の年率'], 2), fe['①期待の年率']),
                最大下落=(round(a['最大下落'], 1), fe['④最大下落']))
    ok2 = all(abs(x - y) <= 0.051 for x, y in reg2.values())  # measure の表示は P15π 小数1桁（25.7 対 25.65）＝回した後に表示の桁へ直した（a736bcf の後）
    k4, _ = N.chips_adj(rows, assets)
    vt = N.variants(F, rows, chains, k4)
    reg3 = N.regress_variants(vt, tab)
    ch_jpy, _ = U.jpy_chains(chains)
    tabj = U.measure(F, rows, ch_jpy, mega=mega)
    vtj = N.variants(F, rows, ch_jpy, k4)
    reg4 = N.regress_variants(vtj, tabj)
    doc = dict(generated=datetime.date.today().isoformat(), tool='night/avuv_swap_check.py', 形=F,
               回帰={'① VBR を R.main で作り直して一致': dict(ok=ok1, 差=reg1), '② 今が form_eval の今の main と一致': dict(ok=ok2, 値=reg2),
                   '③ 感度の主と measure（USD）': {k: v for k, v in reg3.items() if k != 'rows'},
                   '④ 同（円）': {k: v for k, v in reg4.items() if k != 'rows'}},
               代わり=dict(選んだ=best, 候補=pick), 楽天の一覧にAVUV=('AVUV' in rk), 経費率=dict(AVUV=er, VBR=0.0007))
    if not (ok1 and ok2 and reg3['ok'] and reg4['ok']):
        doc['判定'] = '回帰の検査に失敗＝止めた'
        json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
        raise SystemExit('回帰の検査に失敗')
    C = U.century_parts()
    sv = AC.french_small_hibm(M, 0.0)
    C['parts']['AVUV'] = sv
    C['parts']['VBR'] = sv
    U.MONTHLY_OK.update({'AVUV', 'VBR'})
    cc, _, _ = U.castle_copy()
    cent = {nm: U.century_monthly(U.whole(f, cc)) for nm, f in F.items()}
    frames = {'USD・崩れあり（主）': (vt, W), 'USD・ドットコム級なし': (vt, WD), '円・崩れあり': (vtj, W)}
    judg = {fn: N.judge(v, wn, NEW, CUR) for fn, (v, wn) in frames.items()}
    ins = conds(tab, NEW, CUR, cent[NEW], cent[CUR])
    m = judg['USD・崩れあり（主）']['まとめ']
    verdict = {'堅い価値あり': '替える根拠あり', '前提しだい': '好みの差'}.get(m, '替える根拠はデータに無い')

    def show(r):
        return {k: r[k] for k in ('P15π', 'P15π（A2を外す）', 'P5π（5%未満）', '最悪の世界', 'π加重の平均の年率', 'ぶれ', '最大下落',
                                  '過去の転がる20年で15%以上', '世界ごとの年率')}
    ms = R.months(*OVL)
    real = {}
    for nm, f in F.items():
        tot = sum(f.values())
        s = {k: sum(f[c] / tot * chains[c][k] for c in f) for k in ms}
        real[nm] = AC.stats(s, ms)
    real['AVUV 単体'] = AC.stats(avuv, ms)
    real['VBR 単体'] = AC.stats(chains['VBR'], ms)
    doc.update(判定=dict(決まり=verdict, 主のまとめ=m, 枠ごと={k: v['まとめ'] for k, v in judg.items()},
                       主の感度={k: v for k, v in judg['USD・崩れあり（主）']['感度'].items()}, 保険の3条件=ins),
               物差し={nm: dict(USD=show(tab[W][nm]), 円=show(tabj[W][nm]), 百年=U.strip_century(cent[nm]) if cent[nm] else None) for nm in F},
               本物の記録_2019_10から=real, 秒=round(time.time() - t0, 1))
    json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(doc['判定'], ensure_ascii=False, indent=1, default=str)[:3000])


if __name__ == '__main__':
    main()
