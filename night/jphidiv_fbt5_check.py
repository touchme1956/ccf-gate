#!/usr/bin/env python3
"""night/jphidiv_fbt5_check.py — FBT の5を日本の高配当へ回す形を測る（2026-12-10・参考・判定なし・配分は変えない）

ユーザーの指示「FBT5を日本の高配当にした形を測って」。形と物差しは結果を見る前にこのファイルで固定し、回す前にコミットする。
今（main 2026-12-07）: QQQM 45 / SMH 20 / MISL 15 / AVUV 10 / FBT 10。案: FBT 5 / 日本の高配当 5。
⚠ MISL と AVUV は物差しの行と長い系列が無いので MISL→ITA・AVUV→VBR で代える（12-03〜12-07 の比べと同じ代わり）。
A 本物の記録（円・月次・配当込み）: jphidiv_where.realized をそのまま使う（日本の高配当＝1489.T 2017-03〜・確かめ 1478.T 2015-11〜・
  他の本は unx_assets.build の系列をドル円 DEXJPUS で円に）。月次で −30% 以下か +40% 以上の月があれば止める。
B 長い物差し（unx_assets.measure・USD・崩れあり）: 日本の高配当の長い系列が無いので TOPIX の行で代える（jphidiv_where と同じ）。
読み方（回す前に固定）: A の年率の差・最大下落の差・2022年・積立の比、B の平均・15%以上・5%未満・最悪の世界・最大下落・過去の20年を並べるだけ（判定の名前は付けない）。
使い方: python3 night/jphidiv_fbt5_check.py → out/jphidiv_fbt5_check.json
"""
import datetime, json, os, sys, time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'night'))
OUT = os.path.join(BASE, 'out', 'jphidiv_fbt5_check.json')
NOW = '今（main）'
BASEF = {'QQQM': 45, 'SMH': 20, 'ITA': 15, 'VBR': 10, 'FBT': 10}   # MISL→ITA・AVUV→VBR


def forms(jp):
    f = dict(BASEF); f['FBT'] = 5; f[jp] = 5
    return {NOW: dict(BASEF), 'FBT5→日本の高配当5': f}


def main():
    import unx_assets as U
    import upside_check as UC
    import mw_common as M
    import jphidiv_where as JW
    t0 = time.time()
    res = U.build()
    rows, chains = res['rows'], res['chains']
    jc, fx_url = U.jpy_chains(chains)
    A = {}
    for jp in ('1489.T', '1478.T'):
        s = M.yahoo(jp)
        bad = {m: v for m, v in s.items() if v <= -0.30 or v >= 0.40}
        if bad:
            raise SystemExit(f'{jp} の月次に誤りの疑い: {bad}')
        ser = {a: jc[a] for a in BASEF}; ser['JPHD'] = s
        ms = sorted(m for m in set.intersection(*[set(v) for v in ser.values()]) if m <= 202611)
        JW.NOW = NOW
        A[jp] = dict(窓=(ms[0], ms[-1], len(ms)), 結果=JW.realized(forms('JPHD'), ser, ms))
    F = forms('TOPIX')
    tab = U.measure(F, rows, chains, mega=U.mega_map(rows, sorted({a for f in F.values() for a in f} | {'VOO'})))[UC.W_CRASH]
    keys = ('π加重の平均の年率', 'P15π', 'P5π（5%未満）', '最悪の世界', '最大下落', '過去の転がる20年で15%以上')
    B = {nm: {k: tab[nm][k] for k in keys} for nm in F}
    doc = dict(generated=datetime.date.today().isoformat(), tool='night/jphidiv_fbt5_check.py', kind='参考（判定なし・配分は変えない）',
               question='FBT5を日本の高配当にした形を測って', fx=fx_url, 代わり='MISL→ITA・AVUV→VBR・B の日本の高配当→TOPIX',
               A_本物の記録_円=A, B_長い物差し_TOPIXで代える=B, secs=round(time.time() - t0))
    json.dump(doc, open(OUT, 'w'), ensure_ascii=False, indent=1, default=str)
    for jp, d in A.items():
        print('==', jp, d['窓'])
        for nm, v in d['結果'].items():
            print(f'  {nm:<16} {v}')
    print('== 長い物差し（TOPIX で代える）')
    for nm, v in B.items():
        print(f'  {nm:<16} {v}')


if __name__ == '__main__':
    main()
