#!/usr/bin/env python3
"""night/semi_neutral_check.py — 半導体の過去の勝ちを数えない物差しだけで、今の配分より良い形を探す（2026-12-07・参考・配分は変えない）

ユーザー「結局半導体を多くいれたら数字が良くなるのは検証とは言えない。もっといい案ないの？」
読み方（固定）: これまでの比べで上位に来た形（最終結論・枝の案・11-24）は、どれも半導体を増やした形で、効いていたのは
  直近26年・15年の実績の世界（A1・A2）と過去の積立の実績＝半導体が勝った時代そのもの。そこで
  ★A1・A2・過去の積立の実績を目的にも条件にも使わない。使うのは、
  ①業種の基礎率で割り引いた未来の3つの世界（best15r の FastBR・B/C/D・勝ち業種が次の10年に平均では負ける前提）の平均の年率と年5%未満
  ②100年の代用の30年の積立（NASDAQ100 の入れ替えを数える V1・best15c の CentP・ndx_recon の写し）の中央と最悪
  ③最大下落（ドル・崩れあり＝Fast の mdd）。
★範囲・条件・選び方・確かめはこの頭のとおりで、結果を見る前にこのファイルをコミットする。
  見たもの（選び方を決める前に知っていた数字）: 今の main（MISL→ITA・AVUV→VBR で写した形 50/15/15/XLV10/VBR10）の
    元の物差しの期待の年率 10.65・年15%以上 24.8・最大下落 −63.8（ndx50_1206_check）／best15r（11-01）では
    勝ち業種を減らすと基礎率の平均と年5%未満は良くなるが年15%以上と過去の実績が大きく下がった／ndx_sv_check（11-01）では
    NASDAQ100＋小型バリューが基礎率の物差しで当時の形を上回った（小型バリューの上乗せが続く前提）／need_scan（12-02）では
    VTV（NASDAQ100 から）と FBT（SMH から）が「堅く必要」。
  見ていないもの: 下の範囲を並べた結果・条件を通る形の数・答え。
今の main の写し: NASDAQ100 50 / SMH 15 / ITA 15（MISL の代わり）/ XLV 10 / VBR 10（AVUV の代わり）——物差しに MISL・AVUV の行が無いので
  これまでの比べ（avuv_check・misl_avuv_check）と同じ代わりを使う。
範囲（ETF 側・合計100・5%刻み）: NASDAQ100 30〜60／SMH 0〜20／ITA 0〜20／XLV 0〜20／FBT 0〜15／VBR 0〜25／VTV 0〜20／XLP 0〜15／XLE 0〜10。
  金・国債は方針で入れない。SMH の上限は今の main（15）を少し超えるまで＝半導体を増やして数字を作る道をふさぐ。
条件（今の main の写しと比べ、向きをそろえて 相手 − 1e-12 以上を「悪くならない」）:
  C1 基礎率の世界の年5%未満の確率 ≤ ／ C2 最大下落（ドル）≥ ／ C3 100年の30年の積立の最悪 ≥ ／ C4 100年の30年の積立の中央 ≥。
目的: 条件を通った形のうち、基礎率の世界の平均の年率（主の率＝'主（20年の値）'）が最も高い形
  （0.0001 に丸めて同じなら 基礎率の年5%未満の低い順 → 最大下落の浅い順 → 名前の順）。今の main 自身は必ず通る。
確かめ（答えを裁く・答えは変えない）: F1 基礎率の4つの率（BR.RATES）すべてで答えの平均の年率 ≥ 今の main／
  F2 4つの率すべてで年5%未満 ≤ 今の main。両方通れば「堅く上」、片方だけなら「前提しだい」、両方だめなら「今のまま」と書く。
  さらに 半導体（ETF の中身まで・資産全体は ETF 100%）を S&P500（VOO の中身）以下に縛った形の答えも同じ選び方で出す。
併せて出す（決めるのに使わない）: 答えと今の main の元の物差し（A1・A2 を含む期待の年率・年15%以上・過去の転がる20年）・
  世界ごとの年率・上位10・天井（条件なしの基礎率の平均の最大）。
回帰の検査: (a) 今の形 NOWF と R の V1 の物差しのうち 基礎率の平均・100年の中央・最悪・最大下落が out/ndx_recon_check.json と一致（表示の桁）。
使い方: python3 night/semi_neutral_check.py → out/semi_neutral_check.json
"""
import contextlib, io, itertools, json, os, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'semi_neutral_check.json')

import best15_check as B   # noqa: E402
import best15r_check as BR  # noqa: E402
import best15c_check as BCc  # noqa: E402
import ndx_recon_check as NR  # noqa: E402

FUNDS = ['QQQM', 'SMH', 'ITA', 'XLV', 'FBT', 'VBR', 'VTV', 'XLP', 'XLE']
RANGE = {'QQQM': (30, 60), 'SMH': (0, 20), 'ITA': (0, 20), 'XLV': (0, 20), 'FBT': (0, 15),
         'VBR': (0, 25), 'VTV': (0, 20), 'XLP': (0, 15), 'XLE': (0, 10)}
STEP, EPS, TIE = 5, 1e-12, 1e-4
MAIN = {'QQQM': 50, 'SMH': 15, 'ITA': 15, 'XLV': 10, 'VBR': 10}
MAIN_RATE = '主（20年の値）'
r = NR.r


def log(*a):
    print('[semi_neutral]', *a, file=sys.stderr, flush=True)


def name(f):
    ja = {'QQQM': 'NASDAQ100'}
    return ' / '.join(f'{ja.get(c, c)} {f[c]}' for c in FUNDS if f.get(c))


def grid():
    lo = {c: RANGE[c][0] // STEP for c in FUNDS}
    hi = {c: RANGE[c][1] // STEP for c in FUNDS}
    tot = 100 // STEP
    out = []
    for combo in itertools.product(*[range(lo[c], hi[c] + 1) for c in FUNDS[:-1]]):
        rest = tot - sum(combo)
        if lo[FUNDS[-1]] <= rest <= hi[FUNDS[-1]]:
            out.append(dict(zip(FUNDS, [x * STEP for x in combo] + [rest * STEP])))
    return out


def main():
    t0 = time.time()
    import lookthrough as L
    import unx_assets as U
    with contextlib.redirect_stdout(io.StringIO()):
        res = U.build()
    rows, chains = res['rows'], res['chains']
    P = list(BR.POOL)
    C = B.century_extend(U)
    fast = B.Fast(U, rows, chains, P)
    fbr = BR.FastBR(fast)
    st = BR.industry_state()
    vec, _ = BR.industry_vectors(U, rows)
    adj = {k: BR.adj_vector(vec, st, rt, P)[0] for k, rt in BR.RATES.items()}
    qs, _ = NR.build_copies(C)
    ct = BCc.CentP(U, P, {**C['parts'], 'QQQM': qs['V1']})

    # 中身（半導体・NVDA）: beat_ret_check と同じ出どころの順（etf_profiles → bestpf_ext の写し／etf_forward_profiles → VOO は sp500_compare の定数）
    import sp500_compare as SPC
    prof = L.jload(os.path.join(BASE, 'out', 'etf_profiles.json')) or {}
    prof_old = prof.get('etfs') or {}
    pn = json.load(open(os.path.join(BASE, 'out', 'etf_forward_profiles.json'))).get('etfs') or {}
    pn = {**pn, **U.R.EXTRA_PROFILES}
    av = U.X.av_profiles()
    semi = {}
    for c in sorted(set(FUNDS) | {'VOO'}):
        look, unk = L.explode({c: 1e6}, prof)
        if sum(unk.values()) / 1e6 < 0.5:
            semi[c] = dict(semi=sum(v for t, v in look.items() if t in L.SEMI) / 1e6, nvda=look.get('NVDA', 0.0) / 1e6)
            continue
        if c == 'VOO':
            semi[c] = dict(semi=sum(SPC.VOO_SEMI.values()) / 100, nvda=SPC.VOO_SEMI['NVDA'] / 100)
            continue
        if c in U.X.SECTOR_NEW and c in av:
            h = [(x[0], x[1]) for x in U.X.holdings_for_R(c, av[c]) if x and x[0] and x[0] != 'n/a']
        else:
            h = U.R.holdings_of(c, prof_old, pn)
        if not h:
            raise SystemExit(f'中身が読めない本: {c}')
        semi[c] = dict(semi=sum(w for t, w in h if t.upper() in L.SEMI), nvda=sum(w for t, w in h if t.upper() == 'NVDA'))
    log('半導体の割合', {c: round(100 * v['semi'], 1) for c, v in semi.items()})

    def W_of(forms):
        return np.array([[f.get(c, 0) for c in P] for f in forms], dtype=np.float64)

    def ev(A):
        e = fast.eval(A)
        b = {k: fbr.eval(A, a) for k, a in adj.items()}
        cc = BCc.cent_chunked(ct, A)
        sv = np.array([semi[c]['semi'] if c in semi else 0.0 for c in P])
        nv = np.array([semi[c]['nvda'] if c in semi else 0.0 for c in P])
        Wn = 100 * A / A.sum(axis=1, keepdims=True)
        ok = e['ok'] & cc['ok'] & np.logical_and.reduce([b[k]['ok'] for k in b])
        return dict(e=e, b=b, cmed=cc['c30med'], cmin=cc['c30min'], ok=ok,
                    semi=(Wn * sv).sum(axis=1), nvda=(Wn * nv).sum(axis=1))

    # ── 回帰の検査 (a) ──
    ref = json.load(open(os.path.join(BASE, 'out', 'ndx_recon_check.json')))
    Ea = ev(W_of([NR.NOWF, NR.RF]))
    for j, k in enumerate(['今の形', 'R']):
        w = ref[k]['物差し13']['V1']
        got = {NR.YJA[5]: r(Ea['b'][MAIN_RATE]['mean_pi'][j] * 100, NR.YDEC[5]),
               NR.YJA[7]: r(Ea['cmed'][j], NR.YDEC[7]), NR.YJA[8]: r(Ea['cmin'][j], NR.YDEC[8]),
               NR.YJA[3]: r(Ea['e']['mdd'][j] * NR.YSCALE[3] * NR.YSIGN[3], NR.YDEC[3])}
        for kk, v in got.items():
            if w[kk] != v:
                raise SystemExit(f'回帰の検査(a) {k} {kk}: {v} 対 {w[kk]}')
    log('回帰の検査 (a) ✓')

    G = grid()
    A = W_of(G)
    names = [name(f) for f in G]
    E = ev(A)
    bm = E['b'][MAIN_RATE]
    meas = E['ok'] & ~np.isnan(E['cmed']) & ~np.isnan(bm['mean_pi'])
    if name(MAIN) not in names:
        raise SystemExit('今の main が範囲に無い')
    iM = names.index(name(MAIN))
    log('範囲', len(G), '形・測れた', int(meas.sum()), f'{time.time() - t0:.0f}s')
    cond = ((bm['P5'] <= bm['P5'][iM] + EPS) & (E['e']['mdd'] >= E['e']['mdd'][iM] - EPS) &
            (E['cmin'] >= E['cmin'][iM] - EPS) & (E['cmed'] >= E['cmed'][iM] - EPS))
    semi_cap = 100 * semi['VOO']['semi']

    def order(mask):
        idx = [int(i) for i in np.where(mask & meas)[0]]
        idx.sort(key=lambda i: (-round(float(bm['mean_pi'][i]) / TIE), float(bm['P5'][i]), -float(E['e']['mdd'][i]), names[i]))
        return idx

    def row(i):
        e = E['e']
        return dict(
            形=names[i], ETF側の比={('NASDAQ100' if c == 'QQQM' else c): G[i][c] for c in FUNDS if G[i][c]},
            基礎率の世界=dict(平均の年率={k: r(100 * E['b'][k]['mean_pi'][i], 2) for k in adj},
                         年5パーセント未満={k: r(100 * E['b'][k]['P5'][i], 1) for k in adj},
                         年15パーセント以上=r(100 * bm['P15'][i], 1),
                         世界ごと={w: r(100 * bm[w][i], 2) for w in ('B', 'C', 'D')}),
            百年の30年の積立=dict(中央=r(E['cmed'][i], 3), 最悪=r(E['cmin'][i], 3)),
            最大下落=r(100 * e['mdd'][i], 1), 半導体=r(E['semi'][i], 1), NVDA=r(E['nvda'][i], 1),
            元の物差し=dict(期待の年率=r(100 * e['mean_pi'][i], 2), 年15パーセント以上=r(100 * e['P15'][i], 1),
                         過去の転がる20年で15パーセント以上=r(100 * e['past20'][i], 1)))

    def verdict(i):
        f1 = all(E['b'][k]['mean_pi'][i] >= E['b'][k]['mean_pi'][iM] - EPS for k in adj)
        f2 = all(E['b'][k]['P5'][i] <= E['b'][k]['P5'][iM] + EPS for k in adj)
        return dict(F1=f1, F2=f2, 読み=('今の main そのもの' if i == iM else '堅く上' if f1 and f2 else '前提しだい' if f1 or f2 else '今のまま'))

    ok_idx = order(cond)
    ans = ok_idx[0]
    cap_idx = order(cond & (E['semi'] <= semi_cap + EPS))
    ceil = order(np.ones(len(G), dtype=bool))
    out = dict(
        generated=time.strftime('%Y-%m-%d'), tool='night/semi_neutral_check.py',
        kind='参考（範囲・条件・選び方は頭に固定し回す前にコミット・配分は変えない）',
        範囲=dict(本=FUNDS, 刻み=STEP, 上下限={('NASDAQ100' if c == 'QQQM' else c): RANGE[c] for c in FUNDS}, 形の数=len(G), 測れた=int(meas.sum())),
        SP500の半導体=r(semi_cap, 1), 条件を通った形の数=len(ok_idx),
        今のmain=row(iM), 答え=dict(row(ans), 確かめ=verdict(ans)), 答えは今のmainか=(ans == iM),
        半導体をSP500以下に縛った答え=(dict(row(cap_idx[0]), 確かめ=verdict(cap_idx[0])) if cap_idx else None),
        上位10=[dict(row(i), 確かめ=verdict(i)) for i in ok_idx[:10]], 条件なしの天井=row(ceil[0]),
        secs=round(time.time() - t0, 1))
    with open(OUT, 'w') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    log('書いた', OUT, f'{time.time() - t0:.0f}s')
    print(json.dumps(dict(通った=len(ok_idx), 答え=names[ans], 確かめ=verdict(ans)['読み'],
                          縛った答え=(names[cap_idx[0]] if cap_idx else None), 天井=names[ceil[0]]), ensure_ascii=False))


if __name__ == '__main__':
    main()
