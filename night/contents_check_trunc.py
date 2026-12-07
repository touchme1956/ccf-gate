# 事後の是正（2026-12-07）: VOO は上位145社＝重さの81%しか持っていないので、ほかの ETF も上位81%で切って同じ土俵で比べ直す
import sys; sys.path.insert(0,'night'); import contents_check as C
orig=C.load_funds
def lf():
    E=orig()
    for k,v in E.items():
        if k=='VOO': continue
        h=sorted(v['h'],key=lambda z:-z[1]); tot=sum(w for _,w in h); s=0; out=[]
        for t,w in h:
            if s/tot>=0.8142: break
            out.append((t,w)); s+=w
        v['h']=out
    return E
C.load_funds=lf; import os; C.OUT=os.path.join(C.BASE,'out','contents_check_trunc.json')
C.main()
