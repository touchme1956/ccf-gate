"""night/deep_g4_check.py — G4（35/25/ITA15/FBT10/AVUV5/XLE10）を深く確かめる（2026-12-30・参考・ユーザー「もっと深く検証して」）
回す前に固定する決め方（形: 今の main・私の案・G4・G3・混ぜた形）:
A 近所: XLE を 0/5/10/15/20 にして私の案の他の本から比で出す形・XLE10 を1本から出す形（QQQM/SMH/ITA/FBT/AVUV）を、いつもの物差し（U.measure）で。
B 本物の記録（実物と代理のつなぎ・円・2000-09〜2026-09）: 暦年・暴落の局面（2000-09〜2002-09・2007-11〜2009-02・2020-01〜2020-03・2022-01〜2022-10）・最悪の12か月。
C 転がる積立（円）: 10/15/20年の毎月の積立の倍率で、G4 が私の案・今の main を上回った窓の割合と比の中央・最悪。
D ブロック・ブートストラップ（円・12か月の塊・5,000本・20年の毎月の積立・種 20261230）: 年率（内部収益率）の中央・下位10%・年5%未満・年15%以上の割合と、G4−私の案の差。
E 100年の写し（unstable_money と同じ・実質）: 転がる20年の実質年率で G4 が私の案を上回った割合・最悪の20年。
F エネルギーの基礎率: French の Oil の市場の比重の推移と、比重が最大だった年からの10年・20年の市場との差（後知恵の向きを名指し）。
G 一緒に崩れるか: QQQ（QQQM の鎖）が最も悪かった1割の月の、XLE・ITA・FBT・AVUV の平均（ドル・円）。
"""
import math, csv, datetime, json, os, subprocess, sys, time
import numpy as np

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'deep_g4_check.json')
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


FORMS = {'今の main（45/SMH20/AVUV20/VT15）': {'QQQM': 45, 'SMH': 20, 'AVUV': 20, 'VT': 15},
         '私の案（40/25/ITA15/FBT10/AVUV10）': {'QQQM': 40, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 10},
         'G4（35/25/ITA15/FBT10/AVUV5/XLE10）': {'QQQM': 35, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 5, 'XLE': 10},
         'G3（25/25/ITA10/FBT10/AVUV10/XLE10/VEA10）': {'QQQM': 25, 'SMH': 25, 'ITA': 10, 'FBT': 10, 'AVUV': 10, 'XLE': 10, 'VEA': 10},
         '混ぜた形（20/15/ITA5/FBT5/AVUV20/XLE20/VTV15）': {'QQQM': 20, 'SMH': 15, 'ITA': 5, 'FBT': 5, 'AVUV': 20, 'XLE': 20, 'VTV': 15}}
MINE, G4 = '私の案（40/25/ITA15/FBT10/AVUV10）', 'G4（35/25/ITA15/FBT10/AVUV5/XLE10）'
NOWK = '今の main（45/SMH20/AVUV20/VT15）'
CRASH = {'ITバブル崩壊 2000-09〜2002-09': (200009, 200209), '金融危機 2007-11〜2009-02': (200711, 200902),
         'コロナ 2020-01〜03': (202001, 202003), '物価高と利上げ 2022-01〜10': (202201, 202210)}


def irr(mult, n):
    lo, hi = -0.99, 1.0
    for _ in range(80):
        r = (lo + hi) / 2
        m = (1 + r) ** (1 / 12)
        v = sum(m ** k for k in range(1, n + 1))
        lo, hi = (r, hi) if v < mult else (lo, r)
    return (lo + hi) / 2


def series(f, ch, ms):
    t = sum(f.values())
    return [sum(f[c] / t * ch[c][m] for c in f) for m in ms]


def dca(rs):
    v = 0.0
    for x in rs:
        v = (v + 1) * (1 + x)
    return v


def main():
    import numpy as np
    t0 = time.time()
    M, R, U, rows, chains = build_all()
    ch_jpy, _ = U.jpy_chains(chains)
    res = {}
    # A 近所
    base = dict(FORMS[MINE])
    nb = {}
    for x in (0, 5, 10, 15, 20):
        f = {c: v * (100 - x) / 100 for c, v in base.items()}
        if x:
            f['XLE'] = x
        nb[f'XLE{x}（他の本から比で）'] = f
    for src in base:
        f = dict(base); f[src] -= 10; f['XLE'] = 10
        nb[f'XLE10（{src} から）'] = {k: v for k, v in f.items() if v > 0}
    nb.update(FORMS)
    mega = U.mega_map(rows, sorted({a for f in nb.values() for a in f} | {'VOO'}))
    tab = U.measure(nb, rows, chains, mega=mega)
    W = sorted(tab, key=lambda k: 0 if '崩れ' in k else 1)[0]
    keys = ('π加重の平均の年率', 'P15π', 'P5π（5%未満）', '最大下落', '過去の転がる20年で15%以上')
    res['A 近所（いつもの物差し・' + W + '）'] = {k: {kk: (round(tab[W][k][kk], 2) if isinstance(tab[W][k][kk], float) else tab[W][k][kk]) for kk in keys} for k in nb}
    # B 本物の記録
    names = sorted({a for f in FORMS.values() for a in f})
    ms = [m for m in R.months(200009, 202609) if all(m in ch_jpy[c] for c in names)]
    S = {k: dict(zip(ms, series(f, ch_jpy, ms))) for k, f in FORMS.items()}
    B = {}
    for k, s in S.items():
        cal = {}
        for y in range(2001, 2026):
            mm = [m for m in ms if m // 100 == y]
            if len(mm) == 12:
                cal[y] = round(100 * (math.prod(1 + s[m] for m in mm) - 1), 1)
        cr = {n: round(100 * (math.prod(1 + s[m] for m in ms if a <= m <= b) - 1), 1) for n, (a, b) in CRASH.items()}
        w12 = min(math.prod(1 + s[ms[i + j]] for j in range(12)) - 1 for i in range(len(ms) - 11))
        g = math.prod(1 + s[m] for m in ms) ** (12 / len(ms)) - 1
        B[k] = dict(年率=round(100 * g, 2), 暴落の局面=cr, 最悪の12か月=round(100 * w12, 1), 暦年=cal)
    res['B 本物の記録（円・' + str(ms[0]) + '〜' + str(ms[-1]) + '）'] = B
    # C 転がる積立
    C = {}
    for n in (120, 180, 240):
        mult = {k: [dca([S[k][ms[i + j]] for j in range(n)]) for i in range(len(ms) - n + 1)] for k in FORMS}
        d = {}
        for other in (MINE, NOWK):
            r = sorted(a / b for a, b in zip(mult[G4], mult[other]))
            d[f'G4 / {other}'] = dict(窓=len(r), 上回った割合=round(sum(x > 1 for x in r) / len(r), 2), 比の中央=round(r[len(r) // 2], 3), 最悪=round(r[0], 3), 最良=round(r[-1], 3))
        d['年率の中央'] = {k: round(100 * irr(sorted(v)[len(v) // 2], n), 2) for k, v in mult.items()}
        d['年率の最悪'] = {k: round(100 * irr(min(v), n), 2) for k, v in mult.items()}
        C[f'{n // 12}年'] = d
    res['C 転がる積立（円）'] = C
    # D ブートストラップ
    rng = np.random.default_rng(20261230)
    X_ = np.array([[S[k][m] for m in ms] for k in FORMS])
    n, L, Nb = 240, 12, 5000
    starts = rng.integers(0, len(ms) - L + 1, size=(Nb, n // L))
    idx = (starts[:, :, None] + np.arange(L)).reshape(Nb, n)
    D = {}
    irrs = {}
    for i, k in enumerate(FORMS):
        r = X_[i][idx]
        v = np.zeros(Nb)
        for t in range(n):
            v = (v + 1) * (1 + r[:, t])
        ir = np.array([irr(x, n) for x in v])
        irrs[k] = ir
        D[k] = dict(中央=round(100 * float(np.median(ir)), 2), 下位10=round(100 * float(np.quantile(ir, 0.1)), 2),
                    上位10=round(100 * float(np.quantile(ir, 0.9)), 2),
                    年5未満=round(float((ir < 0.05).mean()), 3), 年15以上=round(float((ir >= 0.15).mean()), 3))
    dd = irrs[G4] - irrs[MINE]
    D['G4−私の案（同じ道）'] = dict(中央=round(100 * float(np.median(dd)), 2), G4が上の割合=round(float((dd > 0).mean()), 3),
                               下位10=round(100 * float(np.quantile(dd, 0.1)), 2), 上位10=round(100 * float(np.quantile(dd, 0.9)), 2))
    res['D ブートストラップ（円・20年積立・12か月の塊・5000本）'] = D
    # E 100年
    import unstable_money as UM
    A, infl, years, _ = UM.load()
    nm_ = list(A)
    RR = np.array([(1 + A[k]) / (1 + infl) - 1 for k in nm_])
    def vec(f):
        g = {}
        for c, v in f.items():
            c2 = 'VOO' if c in ('VT', 'VEA') else c
            g[c2] = g.get(c2, 0) + v
        return np.array([g.get(k, 0) / sum(g.values()) for k in nm_])
    rr = {k: vec(f) @ RR for k, f in FORMS.items()}
    def roll(r, n=20):
        return [float(np.exp(np.log1p(r[i:i + n]).mean()) - 1) for i in range(len(r) - n + 1)]
    E = {k: dict(最悪の20年=round(100 * min(roll(r)), 2), 中央の20年=round(100 * sorted(roll(r))[len(roll(r)) // 2], 2)) for k, r in rr.items()}
    a, b = roll(rr[G4]), roll(rr[MINE])
    E['G4 が私の案を上回った20年の割合'] = round(sum(x > y for x, y in zip(a, b)) / len(a), 2)
    E['G4 が今の main を上回った20年の割合'] = round(sum(x > y for x, y in zip(a, roll(rr[NOWK]))) / len(a), 2)
    res['E 100年の写し（実質・転がる20年・VT と VEA は米国株全体で代える）'] = E
    # F エネルギーの基礎率
    import future30 as F
    cols, ret, capm, me, be, share, mkt = F.load()
    oil = {y: share['Oil'][y] + share.get('Coal', {}).get(y, 0) for y in share['Oil']}
    peak = max(oil, key=oil.get)
    def ex(y0, n):
        ms2 = [m for m in sorted(mkt) if (y0 + 1) * 100 < m <= (y0 + 1 + n) * 100]
        if len(ms2) < 12 * n:
            return None
        o = math.prod(1 + A_ for A_ in [sum(capm.get(i, {}).get(m, 0) * ret[i].get(m, 0) for i in ('Oil', 'Coal')) / max(1e-12, sum(capm.get(i, {}).get(m, 0) for i in ('Oil', 'Coal'))) for m in ms2])
        k = math.prod(1 + mkt[m] for m in ms2)
        return round(100 * ((o ** (1 / n)) - (k ** (1 / n))), 2)
    res['F エネルギーの基礎率'] = dict(比重_10年ごと={y: round(100 * oil[y], 1) for y in sorted(oil) if y % 10 == 0 or y == max(oil)},
                                 最大の年=peak, 最大の比重=round(100 * oil[peak], 1), 最大の年からの10年_市場との差=ex(peak, 10), 同20年=ex(peak, 20),
                                 注='最大の年は後から分かる年（後知恵の向き）')
    # G 一緒に崩れるか
    Gd = {}
    for lab, ch in (('ドル', chains), ('円', ch_jpy)):
        mm = [m for m in R.months(200009, 202609) if all(m in ch[c] for c in ('QQQM', 'XLE', 'ITA', 'FBT', 'AVUV', 'SMH'))]
        q = sorted(mm, key=lambda m: ch['QQQM'][m])[:max(1, len(mm) // 10)]
        Gd[lab] = {c: round(100 * sum(ch[c][m] for m in q) / len(q), 2) for c in ('QQQM', 'SMH', 'XLE', 'ITA', 'FBT', 'AVUV')}
        Gd[lab]['月数'] = len(q)
    res['G QQQ が最も悪かった1割の月の平均（%）'] = Gd
    res['秒'] = round(time.time() - t0)
    json.dump(dict(generated=datetime.date.today().isoformat(), tool='night/deep_g4_check.py', 形=FORMS, **res), open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
