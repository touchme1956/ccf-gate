"""night/unstable_money.py — お金が不安定な時代に崩れにくい形を、約100年の業種の写しで探す（2026-12-30・参考・ユーザー「お金が不安定になる時代でこれが最も成功する？もっと幅広い視点でみて成功するものを導き出して」）
回す前に固定する決め方:
- 写し（Ken French・時価加重・月次→暦年）: QQQM＝テック3業種65%＋市場35%（unx_assets と同じ）・SMH＝Chips・ITA＝Aero+Guns・
  XLV＝Drugs+MedEq+Hlth・FBT＝Drugs・XLU＝Util・XLP＝Food+Soda+Beer+Smoke+Hshld・XLE＝Oil+Coal・XLB＝Mines+Steel+Chems・
  VOO＝米国株全体・AVUV＝小型バリュー（SMALL HiBM）・VUG＝大型成長（BIG LoBM）・VTV＝大型バリュー（BIG HiBM）。
  VT は100年の写しが無いので米国株全体で代える（形の表だけ）。金・国債は方針で入れない。費用は引かない（写しは指数）。
- 物価: Damodaran の年次の物価上昇率（1928〜2025）。全部 実質（物価を引いた）年率で比べる。
- お金が不安定な局面: L1 1929〜1945（恐慌のデフレ→戦時の物価高）・L2 1966〜1981（物価高と停滞）・L3 2000〜2012（2回の暴落と金融危機）・
  L4 2013〜2025（金融緩和と2021〜22の物価高）・L5 物価上昇率が年5%以上の年だけ（つなげた幾何平均）。
- 探し方: 13本から最大5本・10%刻み・1本40%まで。条件＝全期間（1928〜2025）の実質年率が米国株全体以上。
  目的＝L1〜L5 の実質年率のいちばん悪い値を最大に（どの局面でも崩れにくい形）。
- 感度: S1 L1 を外す（戦前は今と違う）／S2 1本30%まで／S3 条件を外す。
- 並べる形: 答え・今の main・私の案・守りの答え（XLP40/XLU25/XLV20/VUG15）・米国株全体。
"""
import itertools, json, math, os, sys, time
import numpy as np
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'unstable_money.json')
REG = {'L1 1929〜1945': (1929, 1945), 'L2 1966〜1981': (1966, 1981), 'L3 2000〜2012': (2000, 2012), 'L4 2013〜2025': (2013, 2025)}
FULL = (1928, 2025)
FORMS = {'今の main（45/SMH20/AVUV20/VT15）': {'QQQM': 45, 'SMH': 20, 'AVUV': 20, 'VOO': 15},
         '私の案（40/25/ITA15/FBT10/AVUV10）': {'QQQM': 40, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 10},
         '守りの答え（XLP40/XLU25/XLV20/VUG15）': {'XLP': 40, 'XLU': 25, 'XLV': 20, 'VUG': 15},
         '米国株全体 100': {'VOO': 100}}


def load():
    import future30 as F
    import gaps_common as G
    import mw_common as M
    import unx_assets as U
    cols, ret, capm, me, be, share, mkt = F.load()
    allm = sorted(mkt)
    tech = G.french_tech()
    cw = lambda L: F.capw(ret, capm, L, allm)
    bm = M.french_series('6_Portfolios_2x3', want='Average Value Weighted Returns')
    P = {'QQQM': F.mix([(0.65, tech), (0.35, mkt)], allm), 'SMH': ret['Chips'], 'ITA': cw(['Aero', 'Guns']),
         'XLV': cw(['Drugs', 'MedEq', 'Hlth']), 'FBT': ret['Drugs'], 'XLU': ret['Util'],
         'XLP': cw(['Food', 'Soda', 'Beer', 'Smoke', 'Hshld']), 'XLE': cw(['Oil', 'Coal']), 'XLB': cw(['Mines', 'Steel', 'Chems']),
         'VOO': mkt, 'AVUV': bm['SMALL HiBM'], 'VUG': bm['BIG LoBM'], 'VTV': bm['BIG HiBM']}
    d, _ = U.damodaran()
    cpi, src = U.damodaran_cpi(d)
    years = list(range(FULL[0], FULL[1] + 1))
    A = {}
    for k, s in P.items():
        a = []
        for y in years:
            ms = [y * 100 + i for i in range(1, 13)]
            a.append(math.prod(1 + s[m] for m in ms) - 1)
        A[k] = np.array(a)
    infl = np.array([cpi[y] for y in years])
    return A, infl, years, src


def main():
    t0 = time.time()
    A, infl, years, src = load()
    names = list(A)
    R = np.array([(1 + A[k]) / (1 + infl) - 1 for k in names])     # 実質・本×年
    yi = {y: i for i, y in enumerate(years)}
    masks = {k: np.array([a <= y <= b for y in years]) for k, (a, b) in REG.items()}
    masks['L5 物価上昇率5%以上の年'] = infl >= 0.05
    full = np.ones(len(years), bool)

    def geo(r, m):
        x = r[..., m]
        return np.exp(np.log1p(x).mean(axis=-1)) - 1

    def table(w):
        r = w @ R
        d = {k: round(100 * float(geo(r, m)), 2) for k, m in masks.items()}
        d['全期間 1928〜2025'] = round(100 * float(geo(r, full)), 2)
        v = np.cumprod(1 + r); pk = np.maximum.accumulate(v)
        d['実質の最大下落（年次）'] = round(100 * float((v / pk - 1).min()), 1)
        return d

    vec = lambda f: np.array([f.get(k, 0) / sum(f.values()) for k in names])
    base_full = float(geo(R[names.index('VOO')], full))
    # 形を全部作る（10%刻み・最大5本・1本 cap まで）
    def forms(cap):
        u = int(round(cap * 10))
        out = []
        for n in range(1, 6):
            for idx in itertools.combinations(range(len(names)), n):
                for c in itertools.product(range(1, u + 1), repeat=n):
                    if sum(c) == 10:
                        w = np.zeros(len(names)); w[list(idx)] = np.array(c) / 10; out.append(w)
        return np.array(out)

    def search(cap=0.4, drop=(), cond=True):
        W = forms(cap)
        RR = W @ R
        fullv = geo(RR, full)
        regs = [k for k in masks if k not in drop]
        M_ = np.stack([geo(RR, masks[k]) for k in regs], axis=1)
        worst = M_.min(axis=1)
        ok = fullv >= base_full - 1e-12 if cond else np.ones(len(W), bool)
        idx = np.argsort(-np.where(ok, worst, -9))[:5]
        return [dict(形={names[j]: int(round(100 * W[i, j])) for j in range(len(names)) if W[i, j] > 0},
                     いちばん悪い局面の実質年率=round(100 * float(worst[i]), 2), 全期間=round(100 * float(fullv[i]), 2)) for i in idx], int(ok.sum()), len(W)

    res = dict(物価の出所=src)
    top, nok, nall = search()
    res['主（L1〜L5・1本40%まで・全期間で米国株全体以上）'] = dict(上位5=top, 条件を通った形=nok, 形の数=nall)
    res['感度'] = {'S1 L1 を外す': search(drop=('L1 1929〜1945',))[0][:3], 'S2 1本30%まで': search(cap=0.3)[0][:3],
                   'S3 条件を外す': search(cond=False)[0][:3]}
    fs = dict(FORMS); fs['答え（主）'] = top[0]['形']
    res['形ごとの実質年率（%）'] = {k: table(vec(f)) for k, f in fs.items()}
    res['1本ずつの実質年率（%）'] = {k: table(vec({k: 1})) for k in names}
    res['物価上昇率5%以上の年'] = [y for y, m in zip(years, masks['L5 物価上昇率5%以上の年']) if m]
    res['秒'] = round(time.time() - t0)
    json.dump(dict(tool='night/unstable_money.py', **res), open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
