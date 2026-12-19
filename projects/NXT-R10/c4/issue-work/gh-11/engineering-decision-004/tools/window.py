import csv, math
# 制造/EVT/高压上电 HOLD；偏心 0.075 与蚀铜 0.020 为假定值，非认证值
rows=[("VH_standard",2.44,1.62,1.70,1.83),("VH_controlled",2.44,1.65,1.70,1.75),("SW",1.905,1.02,1.10,1.23),("C32",1.6,.72,.8,.93)]
d=math.hypot(.88,.70)
f=lambda v:"NA" if v is None else f"{v:.5f}"
out=[]
for c,p,hmin,hnom,hmax in rows:
    ring=(p-hnom)/2; stress=(p-hmax)/2-.075-.020
    if c=="SW": fit=[h-d for h in (hmin,hnom,hmax)]
    else: fit=[None,None,None]
    out.append([c,f(p),f(hmin),f(hnom),f(hmax),f(ring),f(stress),*map(f,fit),"HOLD"])
with open("PTH-WINDOW.csv","w",newline="",encoding="utf-8-sig") as fh:
    w=csv.writer(fh,lineterminator="\n")
    w.writerow(["case","pad_mm","h_min","h_nom","h_max","nom_ring","stress_ring","diag_fit_min","diag_fit_nom","diag_fit_max","decision"])
    w.writerows(out)
for r in out: print(r)
