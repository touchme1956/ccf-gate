#!/usr/bin/env python3
"""ETF の『中身』で今の形と候補を比べ、理想の形を選ぶ（contents_check・2026-12-06・参考・配分は不変）。

ユーザー「過去のリターンではなく中身で検証してさらに候補を探すなどして最も理想のポートフォリオを提案してほしい」。
過去の値動きは一切使わない。ETF の保有（out/etf_profiles.json・out/etf_forward_profiles.json・VOO は
Alpha Vantage 2026-12-04 の上位145社〔out/_nx_cache/contents/〕）を会社に分け、会社ごとの決算（SEC XBRL frames・
us-gaap・暦年2025〔無ければ2024〕と3年前）と今日の株価（Yahoo）から次を作り、保有の重みで平均する。

  会社ごとの物差し（決めておく・回す前にコミット）
   OPA  営業利益÷総資産            （収益性・この repo の歴史検証で2007年以降も効いた側〔書庫:19909・GP/A・cop_at〕）
   GPA  粗利÷総資産                 （同上・粗利が無ければ 売上−売上原価）
   EY   純利益÷時価総額（益回り）    （割安・米国大型では2007年以降は弱い＝重みは小さく）
   FCFY (営業CF−設備投資)÷時価総額
   DIL  希薄化後の株数の年率の増え方 （低いほど良い・世界の JKP で頑丈〔書庫:19909〕）
   LOSS 赤字の会社の重み             （大損の裾〔書庫:19879〕）
   GRW  売上の3年の年率             （表示だけ・伸びはリターンを当てなかった〔書庫:19879・18683〕）
  会社の値の検問: EY・FCFY は −1〜+0.5 の外を測れない扱い（BRK-B のような株数の基準の違い）・
   総資産が無い社は OPA/GPA を測れない・米国の会計（us-gaap）で決算を出さない社（ASML・TSM・SAP 等）は測れない。
   測れない重みは平均から外し、被覆（測れた重み）を必ず出す＝0と読まない（絶対のルール7）。

  ETF の採点（S）＝ VOO との差を候補の中のばらつき（標準偏差）で割って足す:
     S = 0.25·OPA + 0.15·GPA + 0.15·EY + 0.15·FCFY + 0.20·(−DIL) + 0.10·(−LOSS)
  形の値は ETF の値の重み付き平均（物差しは保有の重みで線形）。

  探す範囲（形）: 楽天で買える候補（＋AVUV）を単体の S で並べた上位12本の中から、NASDAQ100（QQQM）40〜60%
   （ユーザー「NASDAQは40%は欲しい」）＋ほかの本 5〜30%・5%刻み・本数は QQQM を入れて最大5本。
  条件: ①中身の1社の比重 ≤ 10%（重なりを足した値）②半導体（SMH と SOX の中身の会社）≤ 35%
   ③加重の経費率 ≤ 0.30% ④赤字の重み ≤ 今の main ⑤被覆 ≥ 70%。
   ★追記（初回の実行の後・形の結果を見る前）: ④は初め『≤ VOO』だったが、QQQM 単体の赤字の重みが VOO を上回り
    （QQQM 40%以上の範囲では満たす形が0）条件が成り立たなかったので『≤ 今の main』へ替えた。同じ実行で、空白を含む
    外国株の名前が株価の取得の束ごと落とし（AZO・CRM・KLAC ほか米国株も巻き添え）ていた＝英数字の名前だけを取りに行く形に直した。
    その実行で見たのは ETF ごとの値と main の値だけ（形の並びは0件で見ていない）。
  答え: 条件を通った形のうち S が最大。並べて 今の main・上位10。AVUV は楽天の公式の一覧に無い印。
  ⚠ 中身は2026-08〜12時点の写真・決算は1年分＝循環の山の会社（半導体の記憶装置）は益回りが高く出る。
"""
import json, os, sys, time, itertools, math, urllib.request
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
import industry_trends as IT  # get(url)・SEC にだけ連絡先の名乗り

CACHE = os.path.join(BASE, 'out', '_nx_cache', 'contents')
OUT = os.path.join(BASE, 'out', 'contents_check.json')
W_S = {'OPA': .25, 'GPA': .15, 'EY': .15, 'FCFY': .15, 'DIL': -.20, 'LOSS': -.10}
RAKUTEN_NO = {'XAR', 'PPA', 'IHI', 'IHF', 'FTEC', 'AVUV', 'QQQ', 'VT'}  # 楽天の一覧に無い（AVUV は印で残す）
CAND_SKIP = {'XAR', 'PPA', 'IHI', 'IHF', 'FTEC', 'QQQ', 'VT', 'SMT-MOM', 'RPLUS-SOX', 'NASA'}
MAIN = {'QQQM': 50, 'SMH': 15, 'MISL': 15, 'XLV': 10, 'AVUV': 10}
CORE = ('QQQM', 40, 60)
OTHER_MAX, STEP, MAX_N, TOPK = 30, 5, 5, 12
CAP_NAME, CAP_SEMI, CAP_FEE = 10.0, 35.0, 0.30
USE_LOSS_CAP = True  # 2026-12-07 追加: 事後の感度（contents_check_ev）が外すための口・既定は前と同じ
REV = ['Revenues', 'RevenueFromContractWithCustomerExcludingAssessedTax',
       'RevenueFromContractWithCustomerIncludingAssessedTax', 'SalesRevenueNet']
COGS = ['CostOfRevenue', 'CostOfGoodsAndServicesSold']


def frame(tax, tag, unit, period):
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, f'f_{tax}_{tag}_{unit}_{period}.json')
    if os.path.exists(fn):
        return json.load(open(fn))
    raw = IT.get(f'https://data.sec.gov/api/xbrl/frames/{tax}/{tag}/{unit}/{period}.json')
    time.sleep(0.15)
    d = {}
    if raw:
        for e in json.loads(raw)['data']:
            d[str(e['cik'])] = e['val']
    json.dump(d, open(fn, 'w'))
    return d


def series(tags, unit, yr, instant=False, tax='us-gaap'):
    """CIK→値。候補タグは代替（先のものを優先）。instant は四半期末の Q4→Q1 の順に探す。"""
    out = {}
    pers = [f'CY{yr}Q{q}I' for q in (4, 3, 2, 1)] if instant else [f'CY{yr}']
    for t in tags:
        for p in pers:
            for c, v in frame(tax, t, unit, p).items():
                out.setdefault(c, v)
    return out


def fundamentals():
    F = {}
    for y in (2025, 2024):
        F[y] = dict(rev=series(REV, 'USD', y), gp=series(['GrossProfit'], 'USD', y),
                    cogs=series(COGS, 'USD', y), op=series(['OperatingIncomeLoss'], 'USD', y),
                    ni=series(['NetIncomeLoss'], 'USD', y),
                    ocf=series(['NetCashProvidedByUsedInOperatingActivities'], 'USD', y),
                    capex=series(['PaymentsToAcquirePropertyPlantAndEquipment'], 'USD', y),
                    sh=series(['WeightedAverageNumberOfDilutedSharesOutstanding'], 'shares', y),
                    assets=series(['Assets'], 'USD', y, instant=True))
    for y in (2022, 2021):
        F[y] = dict(rev=series(REV, 'USD', y),
                    sh=series(['WeightedAverageNumberOfDilutedSharesOutstanding'], 'shares', y))
    return F


def prices(tickers):
    fn = os.path.join(CACHE, 'px_20261206.json')
    px = json.load(open(fn)) if os.path.exists(fn) else {}
    import re
    need = [t for t in tickers if re.fullmatch(r'[A-Z0-9][A-Z0-9.\-]{0,9}', t) and px.get(t) is None]
    for i in range(0, len(need), 20):
        b = need[i:i + 20]
        url = 'https://query1.finance.yahoo.com/v7/finance/spark?range=5d&interval=1d&symbols=' + ','.join(b)
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'}), timeout=30)
            for x in json.loads(r.read())['spark']['result']:
                try:
                    m = x['response'][0]['meta']
                    if m.get('currency') == 'USD':
                        px[x['symbol']] = m['regularMarketPrice']
                except Exception:
                    pass
        except Exception as e:
            print('px fail', b[:3], e)
        time.sleep(0.3)
        for t in b:
            px.setdefault(t, None)
    json.dump(px, open(fn, 'w'))
    return px


def load_funds():
    E = {}
    a = json.load(open(os.path.join(BASE, 'out', 'etf_profiles.json')))['etfs']
    for k, v in a.items():
        E[k] = dict(h=[(t, float(w)) for t, w in v.get('h', [])], er=v.get('er'))
    b = json.load(open(os.path.join(BASE, 'out', 'etf_forward_profiles.json')))['etfs']
    for k, v in b.items():
        h = v.get('holdings') or []
        if h and k not in E:
            E[k] = dict(h=[(x[0], float(x[1])) for x in h], er=v.get('er'))
    voo = [l.split() for l in open(os.path.join(CACHE, 'VOO_av_profile_20261204.txt')) if l.strip()]
    E['VOO'] = dict(h=[(t, float(w)) for t, w in voo], er=0.0003)
    ER = {'VUG': .0004, 'VTV': .0004, 'IJR': .0006, 'VIG': .0005, 'VYM': .0006, 'RSP': .002, 'XLE': .0008, 'VBR': .0005}
    for k, v in E.items():
        if v['er'] is None:
            v['er'] = ER.get(k)
    return E


def norm(t):
    return t.replace('.', '-').upper()


def company_metrics(tickers, F, px, cik):
    M = {}
    for t in tickers:
        c = cik.get(t) or cik.get(t.replace('-', '.')) or cik.get(t.replace('-', ''))
        if t in ('GOOG',):
            c = cik.get('GOOGL')
        if not c:
            continue
        c = str(c)
        y = 2025 if c in F[2025]['ni'] else (2024 if c in F[2024]['ni'] else None)
        if y is None:
            continue
        f, f0 = F[y], F[y - 3]
        m = {}
        ni, sh, p = f['ni'].get(c), f['sh'].get(c), px.get(t)
        mc = sh * p if (sh and p) else None
        if mc and mc > 0:
            ey = ni / mc
            m['EY'] = ey if -1 <= ey <= .5 else None
            if c in f['ocf']:
                fy = (f['ocf'][c] - f['capex'].get(c, 0)) / mc
                m['FCFY'] = fy if -1 <= fy <= .5 else None
        A = f['assets'].get(c)
        if A and A > 0:
            if c in f['op']:
                m['OPA'] = f['op'][c] / A
            gp = f['gp'].get(c)
            if gp is None and c in f['rev'] and c in f['cogs']:
                gp = f['rev'][c] - f['cogs'][c]
            if gp is not None:
                m['GPA'] = gp / A
        if sh and f0['sh'].get(c):
            r = sh / f0['sh'][c]
            m['DIL'] = r ** (1 / 3) - 1 if 0.2 < r < 5 else None
        if f['rev'].get(c) and f0['rev'].get(c) and f0['rev'][c] > 0:
            r = f['rev'][c] / f0['rev'][c]
            m['GRW'] = r ** (1 / 3) - 1 if 0.1 < r < 20 else None
        m['LOSS'] = 1.0 if ni < 0 else 0.0
        m['yr'] = y
        M[t] = {k: v for k, v in m.items() if v is not None}
    return M


KEYS = ['OPA', 'GPA', 'EY', 'FCFY', 'DIL', 'LOSS', 'GRW']


def fund_metrics(E, M):
    R = {}
    for k, v in E.items():
        r = {}
        tot = sum(w for _, w in v['h'])
        for key in KEYS:
            s = cw = 0
            for t, w in v['h']:
                x = M.get(norm(t), {}).get(key)
                if x is not None:
                    s += w * x; cw += w
            r[key] = s / cw if cw else None
            r['cov_' + key] = cw / tot if tot else 0
        r['cov'] = r['cov_OPA']
        R[k] = r
    return R


def main():
    E = load_funds()
    cik = {k.upper(): v for k, v in json.load(open(os.path.join(BASE, 'out', '_cik_tickers.json'))).items()}
    tick = sorted({norm(t) for v in E.values() for t, _ in v['h'] if t and t != 'n/a'})
    F = fundamentals()
    px = prices(tick)
    M = company_metrics(tick, F, px, cik)
    R = fund_metrics(E, M)
    semis = {norm(t) for t, _ in E['SMH']['h']} | {norm(t) for t, _ in E['RPLUS-SOX']['h']}
    cands = sorted(k for k in E if k not in CAND_SKIP and k != 'VOO' and R[k]['cov'] >= .5 and E[k]['er'] is not None)
    cands = [k for k in cands if k != 'QQQM']
    sd = {key: (lambda xs: (sum((x - sum(xs) / len(xs)) ** 2 for x in xs) / len(xs)) ** .5)(
        [R[k][key] for k in cands + ['QQQM'] if R[k][key] is not None]) for key in W_S}
    base = R['VOO']

    def mix(form):
        tw = sum(form.values())
        out = {}
        for key in KEYS + ['cov']:
            s = cw = 0
            for f, w in form.items():
                x = R[f][key]
                if x is not None:
                    c = R[f]['cov_' + key] if key != 'cov' else 1
                    s += w * c * x if key != 'cov' else w * x; cw += w * c
            out[key] = s / cw if cw else None
        out['fee'] = sum(w * E[f]['er'] for f, w in form.items()) / tw * 100
        look = {}
        for f, w in form.items():
            for t, x in E[f]['h']:
                look[norm(t)] = look.get(norm(t), 0) + w * x / tw * 100
        if 'GOOG' in look and 'GOOGL' in look:
            look['GOOGL'] += look.pop('GOOG')
        top = max(look.items(), key=lambda z: z[1])
        out['top'] = [top[0], round(top[1], 2)]
        out['semi'] = sum(v for t, v in look.items() if t in semis)
        out['S'] = sum(W_S[key] * (out[key] - base[key]) / sd[key] for key in W_S)
        return out

    import numpy as np
    mainv = mix(MAIN)
    single = {k: mix({'QQQM': 0.0001, k: 100}) for k in cands}
    pool = sorted(cands, key=lambda k: -single[k]['S'])[:TOPK]
    if 'AVUV' in cands and 'AVUV' not in pool:
        pool.append('AVUV')
    funds = ['QQQM'] + pool
    T = sorted({norm(t) for f in funds for t, _ in E[f]['h']})
    ix = {t: i for i, t in enumerate(T)}
    L = np.zeros((len(funds), len(T)))
    for i, f in enumerate(funds):
        for t, x in E[f]['h']:
            L[i, ix[norm(t)]] += x * 100
    if 'GOOG' in ix and 'GOOGL' in ix:
        L[:, ix['GOOGL']] += L[:, ix['GOOG']]; L[:, ix['GOOG']] = 0
    smask = np.array([t in semis for t in T])
    num = {key: np.array([(R[f][key] or 0) * R[f]['cov_' + key] for f in funds]) for key in W_S}
    den = {key: np.array([R[f]['cov_' + key] if R[f][key] is not None else 0 for f in funds]) for key in W_S}
    cov = np.array([R[f]['cov'] for f in funds]); er = np.array([E[f]['er'] for f in funds]) * 100
    forms = []
    for n in range(0, MAX_N):
        for combo in itertools.combinations(range(1, len(funds)), n):
            for core in range(CORE[1], CORE[2] + 1, STEP):
                rest = 100 - core
                if (n == 0) != (rest == 0):
                    continue
                for ws in itertools.product(range(STEP, OTHER_MAX + 1, STEP), repeat=n):
                    if sum(ws) != rest:
                        continue
                    w = np.zeros(len(funds)); w[0] = core
                    for j, x in zip(combo, ws):
                        w[j] = x
                    w /= 100
                    look = w @ L
                    if look.max() > CAP_NAME or look[smask].sum() > CAP_SEMI or w @ er > CAP_FEE or w @ cov < .70:
                        continue
                    v = {key: (w @ num[key]) / (w @ den[key]) for key in W_S}
                    if USE_LOSS_CAP and v['LOSS'] > mainv['LOSS']:
                        continue
                    S = sum(W_S[key] * (v[key] - base[key]) / sd[key] for key in W_S)
                    form = {funds[j]: int(round(w[j] * 100)) for j in range(len(funds)) if w[j] > 0}
                    forms.append((S, form, None))
    forms.sort(key=lambda z: -z[0])
    NPASS = len(forms)
    BYCORE = {c: next(((sc, f) for sc, f, _ in forms if f['QQQM'] == c), None) for c in range(CORE[1], CORE[2] + 1, STEP)}
    NOAV = next(((sc, f) for sc, f, _ in forms if 'AVUV' not in f), None)
    forms = [(s, f, mix(f)) for s, f, _ in forms[:400]]
    forms.sort(key=lambda z: -z[0])
    res = dict(made='2026-12-06', rule=__doc__.split('\n')[0], weights=W_S,
               voo=base, main=dict(form=MAIN, **mix(MAIN)),
               funds={k: dict(R[k], er=E[k]['er'], n=len(E[k]['h']), rakuten=k not in RAKUTEN_NO) for k in E},
               n_forms_pass=NPASS, pool=pool, single={k: round(single[k]['S'], 3) for k in cands},
               top=[dict(m, form=f) for s, f, m in forms[:15]],
               companies_measured=len(M), tickers=len(tick))
    # 本数ごとの最良・AVUV を使わない最良
    res['best_no_avuv'] = dict(mix(NOAV[1]), form=NOAV[1]) if NOAV else None
    res['best_by_core'] = {c: (dict(mix(v[1]), form=v[1]) if v else None) for c, v in BYCORE.items()}
    # 参考（選び方の外・事後）: 今の main から近い形
    REF = [{'QQQM': 50, 'SMH': 15, 'VIG': 20, 'VTV': 15}, {'QQQM': 40, 'SMH': 15, 'VIG': 30, 'VTV': 15},
           {'QQQM': 50, 'SMH': 15, 'MISL': 15, 'XLV': 10, 'VTV': 10}, {'QQQM': 50, 'SMH': 15, 'VIG': 15, 'XLV': 10, 'VTV': 10}]
    res['ref_posthoc'] = [dict(mix(f), form=f) for f in REF]
    json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1, default=float)
    print('companies', len(M), 'of', len(tick), 'forms pass', NPASS, 'pool', pool)
    for k in ['VOO', 'QQQM'] + cands:
        r = R[k]
        print(f"{k:6s} cov{r['cov']:.2f} " + ' '.join(f"{key}{(r[key] or 0)*100:6.1f}" for key in KEYS) + f"  er{E[k]['er']}")
    print('MAIN', {k: (round(v, 4) if isinstance(v, float) else v) for k, v in res['main'].items()})
    for x in res['top'][:10]:
        print(round(x['S'], 3), x['form'], 'top', x['top'], 'semi', round(x['semi'], 1), 'fee', round(x['fee'], 3))


if __name__ == '__main__':
    main()
