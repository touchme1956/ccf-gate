"""night/predictable_mix.py — 当たりやすいものだけで最適な配分を測る（2026-12-30・参考・ユーザー「当たりやすいものだけで最適な配分を測って」）
回す前に固定する決め方:
- 当たりやすいもの＝費用（経費率＋NISA で戻らない配当の外国税＝rows の er_vehicle＋tax_drag）・値動きの大きさ・一緒に動くか（月次の共分散）。
  リターンの差は当たらないとして、株の ETF はどれも費用の前の期待リターンが同じと置く（業種・型・国の上乗せは入れない）。
- 目的: 費用の後の長い先の年率（幾何）＝μ − 費用 − ½×ぶれ²（年率）を最大に。μ は全部同じなので、費用とぶれ（分散の効き）だけで決まる。
- 主の共分散: 円建ての月次（U.jpy_chains）・窓 2000-09〜2026-09（A1）。候補: 株の ETF で楽天の一覧（out/broker_lineup.json）にある本。
  外すもの: 金・国債（方針）・現物の銀や商品（株ではない＝同じ期待リターンと置けない）。窓の月がそろわない本は外す。
- 縛り: 1本 0〜40%・5%刻み・合計100%。連続で解いて（射影勾配）5%へ丸め、2本の間で5%動かす局所探索で改善が止まるまで。
- 感度: S1 ドル建ての共分散／S2 直近10年（2016-10〜2026-09）の共分散／S3 1本30%まで／S4 1本60%まで／S5 楽天に無い本も入れる。
- 並べる形: 答え・今の main（45/SMH20/AVUV20/VT15）・私の案（40/25/ITA15/FBT10/AVUV10）・S&P500 100・全世界 VT 100。
  同じ物差し（ぶれ・費用・過去の最大下落〔円〕）と、参考にいつもの物差し（U.measure）も出す（判定には使わない）。
"""
import csv, datetime, json, os, subprocess, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'predictable_mix.json')
NOW = {'QQQM': 60, 'SMH': 20, 'MISL': 10, 'AVUV': 10}
CUR, NEW = '今（main）', '案（45/SMH20/AVUV20/VT15）'
NEW2 = '参考（AVUV10→VIG10）'
VIG_LAST = 200605
REF = {'参考（50/20/MISL15/AVUV5/FBT10）': {'QQQM': 50, 'SMH': 20, 'MISL': 15, 'AVUV': 5, 'FBT': 10}}

import avuv_check as AC      # noqa: E402
import avuv_swap_check as AS  # noqa: E402


EXCL_POLICY = {'GLD', 'GLDM', 'IAU', 'BAR', 'GDX', 'GDXJ', 'TLT', 'EDV', 'TIP', 'IEF', 'BND', 'AGG', 'UST_HEDGED_2621', 'SHV', 'BIL', 'SGOV', 'VGLT', 'ZROZ'}
EXCL_NONEQ = {'SLV', 'SIVR', 'PPLT', 'DBC', 'GSG', 'PDBC', 'USO', 'CPER'}
CAP, STEP = 0.40, 0.05
WIN_MAIN, WIN_10 = (200009, 202609), (201610, 202609)
FORMS = {'今の main（45/SMH20/AVUV20/VT15）': {'QQQM': 45, 'SMH': 20, 'AVUV': 20, 'VT': 15},
         '私の案（40/25/ITA15/FBT10/AVUV10）': {'QQQM': 40, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 10},
         'S&P500 100': {'VOO': 100}, '全世界 VT 100': {'VT': 100}}


def build_all():
    import mw_common as M
    import etf_forward_rank as R
    import bestpf_ext as X
    import unx_assets as U
    t0 = time.time()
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


def proj_capped(v, cap):
    import numpy as np
    lo, hi = v.min() - 1, v.max() + 1
    for _ in range(100):
        tau = (lo + hi) / 2
        s = np.clip(v - tau, 0, cap).sum()
        lo, hi = (tau, hi) if s > 1 else (lo, tau)
    return np.clip(v - (lo + hi) / 2, 0, cap)


def solve(names, cost, S, cap):
    import numpy as np
    n = len(names)
    if cap * n < 1 - 1e-9:
        cap = 1.0
    f = lambda w: float(-cost @ w - 0.5 * w @ S @ w)
    w = proj_capped(np.ones(n) / n, cap)
    lr = 0.5 / max(np.linalg.eigvalsh(S).max(), 1e-9)
    for _ in range(20000):
        w2 = proj_capped(w + lr * (-cost - S @ w), cap)
        if np.abs(w2 - w).max() < 1e-12:
            break
        w = w2
    k = np.floor(w / STEP + 1e-9).astype(int)
    while k.sum() < round(1 / STEP):
        cand = [i for i in range(n) if (k[i] + 1) * STEP <= cap + 1e-9]
        i = max(cand, key=lambda i: f(np.where(np.arange(n) == i, (k + 1) * STEP, k * STEP)))
        k[i] += 1
    best = f(k * STEP)
    improved = True
    while improved:
        improved = False
        for i in range(n):
            for j in range(n):
                if i == j or k[i] == 0 or (k[j] + 1) * STEP > cap + 1e-9:
                    continue
                k2 = k.copy(); k2[i] -= 1; k2[j] += 1
                v = f(k2 * STEP)
                if v > best + 1e-12:
                    k, best, improved = k2, v, True
    return {names[i]: int(round(k[i] * STEP * 100)) for i in range(n) if k[i]}, f(w), best


def main():
    import numpy as np
    M, R, U, rows, chains = build_all()
    ch_jpy, _ = U.jpy_chains(chains)
    lineup = set(json.load(open(os.path.join(BASE, 'out', 'broker_lineup.json')))['etfs'])
    buyable = lambda c: c in lineup or c in ('QQQM',)

    def universe(win, rak_only, ch):
        ms = R.months(*win)
        out = []
        for c in sorted(rows):
            if c in EXCL_POLICY or c in EXCL_NONEQ or c not in ch:
                continue
            if rows[c].get('er_vehicle') is None or not all(m in ch[c] for m in ms):
                continue
            if rak_only and not buyable(c):
                continue
            out.append(c)
        return out, ms

    def stats(names, ms, ch):
        X_ = np.array([[ch[c][m] for m in ms] for c in names])
        S = np.atleast_2d(np.cov(X_)) * 12
        cost = np.array([rows[c]['er_vehicle'] + (rows[c].get('tax_drag') or 0.0) for c in names])
        return S, cost

    def run(win=WIN_MAIN, ch=None, cap=CAP, rak_only=True):
        ch = ch or ch_jpy
        names, ms = universe(win, rak_only, ch)
        S, cost = stats(names, ms, ch)
        w, fc, fr = solve(names, cost, S, cap)
        return dict(答え=w, 候補の数=len(names), 費用とぶれで引かれる年率_連続=round(-100 * fc, 3), 同_5刻み=round(-100 * fr, 3)), names, ms

    def describe(form, names, ms, ch):
        tot = sum(form.values())
        wv = {c: v / tot for c, v in form.items()}
        miss = [c for c in wv if c not in ch or not all(m in ch[c] for m in ms)]
        if miss:
            return dict(測れない=miss)
        nm = list(wv)
        S, cost = stats(nm, ms, ch)
        w = np.array([wv[c] for c in nm])
        vol = float(np.sqrt(w @ S @ w))
        r = [sum(wv[c] * ch[c][m] for c in nm) for m in ms]
        v, pk, mdd = 1.0, 1.0, 0.0
        for x in r:
            v *= 1 + x; pk = max(pk, v); mdd = min(mdd, v / pk - 1)
        return dict(ぶれ_年率=round(100 * vol, 2), 費用_年率=round(100 * float(cost @ w), 3),
                    引かれる年率_費用とぶれ=round(100 * (float(cost @ w) + 0.5 * vol ** 2), 3),
                    過去の最大下落=round(100 * mdd, 1))

    t0 = time.time()
    res = {}
    main_r, names, ms = run()
    res['主（円・2000-09〜・楽天で買える株の ETF・1本40%まで）'] = main_r
    res['候補'] = names
    sens = {'S1 ドル建て': run(ch=chains)[0], 'S2 直近10年': run(win=WIN_10)[0], 'S3 1本30%まで': run(cap=0.30)[0],
            'S4 1本60%まで': run(cap=0.60)[0], 'S5 楽天に無い本も': run(rak_only=False)[0]}
    res['感度'] = sens
    forms = dict(FORMS)
    forms['答え（主）'] = main_r['答え']
    res['形ごと（円・2000-09〜）'] = {k: describe(f, names, ms, ch_jpy) for k, f in forms.items()}
    _, ms10 = universe(WIN_10, True, ch_jpy)
    res['形ごと（円・直近10年）'] = {k: describe(f, names, ms10, ch_jpy) for k, f in forms.items()}
    try:
        mega = U.mega_map(rows, sorted({a for f in forms.values() for a in f} | {'VOO'}))
        tab = U.measure(forms, rows, chains, mega=mega)
        res['参考 いつもの物差し（判定に使わない）'] = {k: {kk: tab[k][kk] for kk in ('π加重の平均の年率', 'P15π', 'P5π（5%未満）', '最大下落') if kk in tab[k]} for k in forms if k in tab}
    except Exception as e:
        res['参考 いつもの物差し（判定に使わない）'] = f'測れない: {e!r}'
    res['秒'] = round(time.time() - t0)
    json.dump(dict(generated=datetime.date.today().isoformat(), tool='night/predictable_mix.py', **res),
              open(OUT, 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1)[:6000])


if __name__ == '__main__':
    main()
