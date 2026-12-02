#!/usr/bin/env python3
"""night/need_scan.py — 過去の実績を使わずに、今の形に足りない ETF があるかを探す（need_scan・2026-12-02・参考・配分は変えない）

ユーザー「ほんとにこれが正解？過去の実績は無視してポートフォリオに必要なETFがないか探して」
★候補・物差し・判定・答えの決まりはこの頭に書いたとおりで、結果を見る前にこのファイルをコミットする。

今の形（origin/main の portfolio.json と照合・違えば止まる）: ETF 側 NASDAQ100 50 / SMH 20 / ITA 15 / XLV 10 / VBR 5（個別株0・MSFT と ASML は別枠）
使う物差し（過去の実績を使わない側だけ）: best15r_check.FastBR＝未来の3つの世界（B 100年の平均＋型の上乗せ×0.5・C JPM 2026・D アナリスト）だけ・
  業種の基礎率（直近10年の勝ち業種・比重が過去最大の業種は次の20年に市場に負けやすい）で各本の年率を補正
  ⓐ 平均（π加重・B .4925 / C .2537 / D .2537） ⓑ 年15%以上の確率 ⓒ 年5%未満の確率 ⓓ 最悪の世界の年率
  使わないもの: A1・A2（直近26年・15年の実績）・過去の転がる積立・最大下落・100年の代用（どれも過去の記録）。参考に最大下落と100年の代用は出す（判定に使わない）
  ⚠ ぶれ・相関（分散の上乗せと確率の幅）は 2000-09〜の値動きから作る＝過去を完全には外せない（感度で共分散を A2 の窓に替え、分散の上乗せを0にする）
候補: best15_check.pool_list() の33本から、今の5本・金と国債（方針）・銀を外した21本
  FBT・XLU・XLP・XLE・XLF・XLI・XLY・XLK・VUG・VTV・IJR・VOO・MOAT・VT・VEA・VWO・PXF・DEM・EPI_LONG・EWY・TOPIX
動かし方: 候補 X に今の5本のどれか S から ETF 側の5%を回す（21×5＝105通り）／参考に10%（S から10・S が5なら S と NASDAQ100 から5ずつ）
感度6本（best15r と同じ）: 主・10年の値・1位の業種を強く・主の半分・分散の上乗せなし・共分散をA2の窓から
判定（候補ごと・出す元のうち最良のもので）:
  N1 堅く必要: ある出す元 S で、6本すべて Δⓐ ≥ +0.05pt ∧ Δⓒ ≤ 0 ∧ Δⓓ ≥ 0
  N2 前提しだい: 主で N1 の3条件を満たすが6本すべてではない
  N3 守りだけ: 主で Δⓒ < 0 ∧ Δⓓ > 0 だが Δⓐ < +0.05pt
  N4 要らない: それ以外
答え: N1 の候補のうち、6本の Δⓐ の最小が最大のもの（同じなら主の Δⓑ が大きい方）。N1 が無ければ「足りない ETF は無い（今のまま）」
併せて出す（判定に使わない）: 業種の中身＝今の形の比重と米国市場の比重の差（薄い業種）・各候補の主の Δⓑ・最大下落・100年の代用
使い方: python3 night/need_scan.py → out/need_scan.json
"""
import contextlib, io, json, os, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'need_scan.json')

import best15_check as B   # noqa: E402
import best15r_check as BR  # noqa: E402

NOW = {'QQQM': 50, 'SMH': 20, 'ITA': 15, 'XLV': 10, 'VBR': 5}
POLICY_EX = {'GDX', 'SLV', 'GLDM', 'EDV', 'TLT', 'TIP', 'UST_HEDGED_2621'}
VARS = ['主', '10年の値', '1位の業種を強く', '主の半分', '分散の上乗せなし', '共分散をA2の窓から']
TH = 0.0005


def check_now():
    t = json.load(open(os.path.join(BASE, 'portfolio.json')))['target']
    w = {('QQQM' if k == 'IFREE-NDX' else k): v for k, v in t['ami_weights'].items() if v}
    if w != NOW or float(t.get('shiro_castle_pct') or 0) != 0:
        raise SystemExit(f'今の形が正本と違う: {w}')


def main():
    t0 = time.time()
    check_now()
    import unx_assets as U
    POOL = B.pool_list()
    cands = [c for c in POOL if c not in NOW and c not in POLICY_EX]
    assert len(cands) == 21, cands
    BR.POOL = POOL
    with contextlib.redirect_stdout(io.StringIO()):
        res = U.build()
    rows, chains = res['rows'], res['chains']
    B.century_extend(U)
    fast, cent = B.Fast(U, rows, chains, POOL), B.Cent(U, POOL)
    fbr = BR.FastBR(fast)
    st = BR.industry_state()
    vec, vchk = BR.industry_vectors(U, rows)
    adj = {nm: BR.adj_vector(vec, st, r, POOL)[0] for nm, r in BR.RATES.items()}
    a0 = adj['主（20年の値）']

    def ev(W, var):
        if var == '主':
            return fbr.eval(W, a0)
        if var == '10年の値':
            return fbr.eval(W, adj['10年の値'])
        if var == '1位の業種を強く':
            return fbr.eval(W, adj['1位の業種を強く（10年の値・Chips −4.0）'])
        if var == '主の半分':
            return fbr.eval(W, adj['主の半分'])
        if var == '分散の上乗せなし':
            return fbr.eval(W, a0, nobonus=True)
        return fbr.eval(W, a0, cov2=True)

    def vecw(form):
        return [form.get(c, 0) for c in POOL]

    forms = {'今': dict(NOW)}
    for x in cands:
        for s in NOW:
            f = dict(NOW); f[s] -= 5; f[x] = 5
            forms[f'{x}5←{s}'] = {k: v for k, v in f.items() if v}
            f = dict(NOW)
            if f[s] >= 10:
                f[s] -= 10
            else:
                f[s] -= 5; f['QQQM'] -= 5
            f[x] = 10
            forms[f'{x}10←{s}'] = {k: v for k, v in f.items() if v}
    names = list(forms)
    W = np.array([vecw(forms[n]) for n in names], dtype=np.float64)
    R = {}
    for var in VARS:
        e = ev(W, var)
        R[var] = {k: np.asarray(e[k]) for k in ('P15', 'P5', 'mean_pi', 'worst', 'mdd')}
    ce = cent.eval(W)
    i0 = 0

    def d(var, k, i):
        return float(R[var][k][i] - R[var][k][i0])

    table, verdict = {}, {}
    for x in cands:
        best = None
        rows_x = {}
        for s in NOW:
            i = names.index(f'{x}5←{s}')
            dd = {v: dict(平均=d(v, 'mean_pi', i), 十五=d(v, 'P15', i), 五未満=d(v, 'P5', i), 最悪=d(v, 'worst', i)) for v in VARS}
            n1 = all(dd[v]['平均'] >= TH and dd[v]['五未満'] <= 0 and dd[v]['最悪'] >= 0 for v in VARS)
            m = dd['主']
            n2 = m['平均'] >= TH and m['五未満'] <= 0 and m['最悪'] >= 0
            n3 = m['五未満'] < 0 and m['最悪'] > 0
            lab = 'N1 堅く必要' if n1 else 'N2 前提しだい' if n2 else 'N3 守りだけ' if n3 else 'N4 要らない'
            minmean = min(dd[v]['平均'] for v in VARS)
            rows_x[s] = dict(判定=lab, 主=dict((k, round(100 * v, 3)) for k, v in m.items()),
                             六本の平均の差の最小=round(100 * minmean, 3),
                             参考_最大下落の差=round(100 * d('主', 'mdd', i), 2),
                             参考_百年の中央の差=round(float(ce['c30med'][i] - ce['c30med'][i0]), 3),
                             _rank=(int(lab[1]), -minmean, -m['十五']))
            j = names.index(f'{x}10←{s}')
            rows_x[s]['参考_10%'] = dict((k, round(100 * d('主', kk, j), 3)) for k, kk in
                                       (('平均', 'mean_pi'), ('十五', 'P15'), ('五未満', 'P5'), ('最悪', 'worst')))
            if best is None or rows_x[s]['_rank'] < rows_x[best]['_rank']:
                best = s
        for s in rows_x:
            rows_x[s].pop('_rank')
        table[x] = rows_x
        verdict[x] = dict(判定=rows_x[best]['判定'], 出す元=best, **{k: rows_x[best][k] for k in ('主', '六本の平均の差の最小')})
    n1 = [x for x in cands if verdict[x]['判定'].startswith('N1')]
    if n1:
        ans = max(n1, key=lambda x: (verdict[x]['六本の平均の差の最小'], verdict[x]['主']['十五']))
        answer = f'{ans} を {verdict[ans]["出す元"]} から5%'
    else:
        answer = '足りない ETF は無い（今のまま）'
    nowv = {v: dict(平均=round(100 * float(R[v]['mean_pi'][0]), 3), 十五=round(100 * float(R[v]['P15'][0]), 2),
                    五未満=round(100 * float(R[v]['P5'][0]), 2), 最悪=round(100 * float(R[v]['worst'][0]), 3)) for v in VARS}
    # 業種の中身（判定に使わない）
    wn = {c: NOW.get(c, 0) / 100 for c in POOL}
    expo = {}
    for c, w in wn.items():
        if not w:
            continue
        for k, v in vec.get(c, {}).items():
            expo[k] = expo.get(k, 0) + w * v
    gap = sorted(((k, expo.get(k, 0) - st['mkt'].get(k, 0)) for k in st['mkt']), key=lambda kv: kv[1])
    out = dict(問い='過去の実績は無視してポートフォリオに必要なETFがないか探して', 日付='2026-12-02', 今=NOW,
               答え=answer, 判定の数={lab: sum(1 for x in cands if verdict[x]['判定'] == lab)
                                    for lab in ('N1 堅く必要', 'N2 前提しだい', 'N3 守りだけ', 'N4 要らない')},
               候補ごとの判定=verdict, 今の値_感度ごと=nowv, 詳しい表=table,
               参考_今の形の業種と市場の差_薄い順=[(k, round(100 * v, 2)) for k, v in gap[:12]],
               参考_厚い順=[(k, round(100 * v, 2)) for k, v in gap[::-1][:8]],
               自己検問=dict(中身の業種の一致={c: bool(v) for c, v in vchk.items() if c in NOW or c in cands}),
               秒=round(time.time() - t0, 1))
    json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ('答え', '判定の数', '候補ごとの判定', '今の値_感度ごと')}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
