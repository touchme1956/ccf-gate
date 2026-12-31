"""night/scenario_mix.py — 未来のいくつかの時代（筋書き）を置き、業種の偏りを縛ったうえで、どの時代でも崩れにくく平均で伸びる形を探す（2026-12-30・参考・ユーザー「業種に偏るリスクなど多角的に見てる？…未来に起きることも予想したうえでポートフォリオ組みたい」）
回す前に固定する決め方:
- 筋書き（20〜30年のうちに来うる時代）と、私の主観の重み（確率ではなく判断の重み・感度で振る）。各筋書きの中身は、似た過去の年（類推の年）の実質年率:
  T1 AI とテックの繁栄が続く・お金余り（重み .30）＝1990〜1999年と2013〜2025年
  T2 物価高と停滞（政府の借金・お金の不安定）（.20）＝1966〜1981年
  T3 バブル崩壊後の長い停滞（.20）＝2000〜2012年
  T4 米国の相対的な衰え・米国外が勝つ（.15）＝1985〜1989年と2003〜2007年
  T5 恐慌・物価下落型の危機（.05）＝1929〜1945年
  T6 平常（.10）＝1928〜2025年の全部
- 写し: unstable_money.load と同じ米国の業種（Ken French）＋ VEA＝JST の米国外（GDP 加重・ドル建て・1928〜2020、2021〜2025は本物の VEA の暦年）。
  VT＝米国株全体60%＋VEA 40%。実質はすべて米国の物価で割る（円で見るときの為替は入れない）。費用は引かない。
- 業種の偏り: 各本の業種の比重（out/etf_profiles.json の sec・無い本は道具の中の概算 SEC_EST）で形の比重を出す。縛り＝1業種（GICS）が40%以下。
  半導体の量（概算 SEMI）も出す（縛りにはしない）。
- 探し方: 候補13本（QQQM・SMH・ITA・FBT・XLV・AVUV・XLE・VTV・XLP・XLU・VEA・VOO・VUG）・最大6本・10%刻み・1本40%まで。
  目的＝重み付きの平均の log(1+実質年率) を最大に。条件＝どの筋書きでも実質年率が 0% 以上・1業種40%以下。
- 感度: K1 重みを全部同じ／K2 T1 を .50（テックの時代が濃い）／K3 T2 を .40（物価高が濃い）／K4 T4 を .35（米国が衰える）／K5 条件の 0% を外す／K6 業種の縛りを外す。
- 並べる形: 答え・今の main・私の案・G4・私の案の NDX→XLE10・米国株全体。
"""
import itertools, json, math, os, sys, time
import numpy as np
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'scenario_mix.json')
SCN = {'T1 AI とテックの繁栄・お金余り': ([(1990, 1999), (2013, 2025)], .30), 'T2 物価高と停滞': ([(1966, 1981)], .20),
       'T3 バブル崩壊後の停滞': ([(2000, 2012)], .20), 'T4 米国の相対的な衰え': ([(1985, 1989), (2003, 2007)], .15),
       'T5 恐慌・物価下落': ([(1929, 1945)], .05), 'T6 平常（全期間）': ([(1928, 2025)], .10)}
CANDS = ['QQQM', 'SMH', 'ITA', 'FBT', 'XLV', 'AVUV', 'XLE', 'VTV', 'XLP', 'XLU', 'VEA', 'VOO', 'VUG']
SEC_EST = {'VOO': {'情報技術': .34, '通信': .10, '一般消費財': .10, '金融': .13, 'ヘルスケア': .09, '資本財': .08, '生活必需品': .05, 'エネルギー': .03, '公益': .02, '素材': .02, '不動産': .02},
           'VEA': {'金融': .23, '資本財': .19, '情報技術': .09, '一般消費財': .10, 'ヘルスケア': .10, '生活必需品': .07, '素材': .07, 'エネルギー': .04, '通信': .04, '公益': .03, '不動産': .02},
           'VTV': {'金融': .23, 'ヘルスケア': .14, '資本財': .14, '情報技術': .09, '生活必需品': .09, 'エネルギー': .07, '公益': .05, '通信': .04, '一般消費財': .05, '素材': .04},
           'VUG': {'情報技術': .52, '通信': .13, '一般消費財': .17, 'ヘルスケア': .06, '資本財': .05, '金融': .04},
           'XLE': {'エネルギー': 1.0}}
SEMI = {'SMH': .90, 'QQQM': .27, 'VUG': .20, 'VOO': .13, 'VEA': .04, 'VTV': .02, 'AVUV': .02}
FORMS = {'今の main（45/SMH20/AVUV20/VT15）': {'QQQM': 45, 'SMH': 20, 'AVUV': 20, 'VOO': 9, 'VEA': 6},
         '私の案（40/25/ITA15/FBT10/AVUV10）': {'QQQM': 40, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 10},
         'G4（35/25/ITA15/FBT10/AVUV5/XLE10）': {'QQQM': 35, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 5, 'XLE': 10},
         '私の案の NDX10→XLE（30/25/ITA15/FBT10/AVUV10/XLE10）': {'QQQM': 30, 'SMH': 25, 'ITA': 15, 'FBT': 10, 'AVUV': 10, 'XLE': 10},
         '米国株全体 100': {'VOO': 100}}


def load():
    import unstable_money as UM
    import mw_common as M
    A, infl, years, src = UM.load()
    import nx_jst as J
    _, data = J.load_raw()
    data = J.mask_prt(data, 'missing')
    W = J.World(data)
    exus = J.bench(W, [c for c in J.UNIVERSE if c != 'USA'], 'usd', 'gdp')
    vea = M.yahoo('VEA')
    for y in range(2021, 2026):
        ms = [y * 100 + i for i in range(1, 13)]
        exus[y] = math.prod(1 + vea[m] for m in ms) - 1
    A['VEA'] = np.array([exus.get(y, np.nan) for y in years])
    prof = json.load(open(os.path.join(BASE, 'out', 'etf_profiles.json')))['etfs']
    sec = {}
    for c in CANDS:
        s = SEC_EST.get(c) or prof[c]['sec']
        s = {('情報技術' if k == 'IT' else k): v for k, v in s.items()}
        t = sum(s.values())
        sec[c] = {k: v / t for k, v in s.items()}
    return A, infl, years, src, sec


def main():
    t0 = time.time()
    A, infl, years, src, sec = load()
    R = np.array([(1 + A[c]) / (1 + infl) - 1 for c in CANDS])
    yr = np.array(years)
    masks = {k: np.zeros(len(years), bool) for k in SCN}
    for k, (ws, _) in SCN.items():
        for a, b in ws:
            masks[k] |= (yr >= a) & (yr <= b)
    secs = sorted({s for c in CANDS for s in sec[c]})
    S_ = np.array([[sec[c].get(s, 0) for s in secs] for c in CANDS])
    semi = np.array([SEMI.get(c, 0) for c in CANDS])

    def scen_g(RR):
        out = {}
        for k, m in masks.items():
            x = RR[..., m]
            ok = ~np.isnan(x)
            out[k] = np.exp(np.where(ok, np.log1p(np.where(ok, x, 0)), 0).sum(-1) / ok.sum(-1)) - 1
        return out

    def forms():
        out = []
        for n in range(1, 7):
            for idx in itertools.combinations(range(len(CANDS)), n):
                for c in itertools.product(range(1, 5), repeat=n):
                    if sum(c) == 10:
                        w = np.zeros(len(CANDS)); w[list(idx)] = np.array(c) / 10; out.append(w)
        return np.array(out)
    Wf = forms()
    G = scen_g(Wf @ R)
    maxsec = (Wf @ S_).max(1)

    def search(p, floor=0.0, cap=0.40):
        ev = sum(p[k] * np.log1p(G[k]) for k in SCN)
        worst = np.min(np.stack([G[k] for k in SCN]), 0)
        ok = (worst >= floor if floor is not None else True) & (maxsec <= cap + 1e-9)
        sc = np.where(ok, ev, -9)
        idx = np.argsort(-sc)[:5]
        return [dict(形={CANDS[j]: int(round(100 * Wf[i, j])) for j in range(len(CANDS)) if Wf[i, j] > 0},
                     重み付きの平均の実質年率=round(100 * float(np.expm1(ev[i])), 2), いちばん悪い筋書き=round(100 * float(worst[i]), 2),
                     最大の業種=round(100 * float(maxsec[i]), 1)) for i in idx], int(np.sum(ok))
    p0 = {k: v for k, (_, v) in SCN.items()}
    top, nok = search(p0)
    res = dict(物価=src, 形の数=len(Wf), 主=dict(上位5=top, 条件を通った形=nok))

    def rew(**kw):
        p = dict(p0)
        for k, v in kw.items():
            key = [s for s in SCN if s.startswith(k)][0]
            p[key] = v
        rest = 1 - sum(p[[s for s in SCN if s.startswith(k)][0]] for k in kw)
        others = [s for s in SCN if not any(s.startswith(k) for k in kw)]
        t = sum(p0[s] for s in others)
        for s in others:
            p[s] = p0[s] / t * rest
        return p
    res['感度'] = {'K1 重みを全部同じ': search({k: 1 / len(SCN) for k in SCN})[0][:3], 'K2 T1 を .50': search(rew(T1=.5))[0][:3],
                   'K3 T2 を .40': search(rew(T2=.4))[0][:3], 'K4 T4 を .35': search(rew(T4=.35))[0][:3],
                   'K5 0% の条件を外す': search(p0, floor=None)[0][:3], 'K6 業種の縛りを外す': search(p0, cap=1.0)[0][:3]}
    fs = dict(FORMS); fs['答え（主）'] = top[0]['形']
    tab = {}
    for nm, f in fs.items():
        w = np.array([f.get(c, 0) / sum(f.values()) for c in CANDS])
        g = scen_g(w @ R)
        ev = sum(p0[k] * math.log1p(float(g[k])) for k in SCN)
        sw = w @ S_
        tab[nm] = dict(筋書きごとの実質年率={k: round(100 * float(v), 2) for k, v in g.items()}, 重み付きの平均=round(100 * math.expm1(ev), 2),
                       業種の比重={secs[i]: round(100 * float(sw[i]), 1) for i in np.argsort(-sw)[:4]}, 半導体の概算=round(100 * float(w @ semi), 1))
    res['形ごと'] = tab
    res['1本ずつ（筋書きごとの実質年率）'] = {c: {k: round(100 * float(v), 2) for k, v in scen_g(R[i]).items()} for i, c in enumerate(CANDS)}
    res['秒'] = round(time.time() - t0)
    json.dump(dict(tool='night/scenario_mix.py', **res), open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == '__main__':
    main()
