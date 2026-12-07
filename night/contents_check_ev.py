# 事後の感度（2026-12-07・ユーザー「赤字かどうかは歴史的に関係ないと出たはずなのに？」）:
# 1990〜2025 の長い検証（書庫:19909）で平均のリターンを分けたのは資本に対する利益（赤字 −0.27%/年 t−0.12・割安さは差なし）。
# 世界の JKP で株数を増やさないことも頑丈。→ 採点を 収益性 OPA .35・GPA .35・希薄化 −.30 に絞り、赤字・益回り・FCF 利回りと
# 赤字の条件④を外す。土俵は contents_check_trunc と同じ（どの ETF も VOO と同じ上位81%で切る）。
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contents_check as C
C.W_S = {'OPA': .35, 'GPA': .35, 'DIL': -.30}
C.USE_LOSS_CAP = False
orig = C.load_funds
def lf():
    E = orig()
    for k, v in E.items():
        if k == 'VOO': continue
        h = sorted(v['h'], key=lambda z: -z[1]); tot = sum(w for _, w in h); s = 0; out = []
        for t, w in h:
            if s / tot >= 0.8142: break
            out.append((t, w)); s += w
        v['h'] = out
    return E
C.load_funds = lf
C.OUT = os.path.join(C.BASE, 'out', 'contents_check_ev.json')
C.main()
