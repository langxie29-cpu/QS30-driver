import json,csv,sys
from pathlib import Path
import numpy as np
from shapely.geometry import LineString,box,Point
from shapely import distance as sdist

def shape(x):
    a,b,c,d=x[4]
    if x[3]=='line':return LineString([(a,b),(c,d)])
    if x[3]=='pad':return box(a-c,b-d,a+c,b+d) if c and d else LineString([(a-c,b-d),(a+c,b+d)]) if c or d else Point(a,b)
    return Point(a,b)

def idx(data,b):return {(x[0],x[1]):x for x in data[b]['copper']}

def main():
    data=json.loads(Path('geometry.json').read_text())
    boards=sorted(data)
    cache={}
    for b in boards:
        for x in data[b]['copper']:
            cache[(b,x[0],x[1])]=shape(x)
    def get(b,o,n):return cache[(b,o,n)]
    def meta(b,o,n):return idx(data,b)[(o,n)]
    def padcount(x):return 1 if x[3]=='pad' else 0
    def sens(x,y,d):return d-0.04-0.1*(padcount(x)+padcount(y))
    def search(b,net,layer,net2=None,only=None):
        xs=[x for x in data[b]['copper'] if x[1]==net and (layer is None or layer in x[2])]
        if only is not None:xs=[x for x in xs if x[0]==only]
        assert xs,(b,net,layer,only)
        ys=[y for y in data[b]['copper'] if y[1]!=net and (net2 is None or y[1]==net2) and (layer is None or layer in y[2])]
        assert ys,(b,net,layer,net2)
        yg=[get(b,y[0],y[1]) for y in ys]
        best_n=None;best_s=None
        for x in xs:
            xg=get(b,x[0],x[1])
            ds=sdist(xg,yg)
            for y,d in zip(ys,ds):
                if not set(x[2])&set(y[2]): continue
                d=float(d)-x[-1]-y[-1]
                s=sens(x,y,d)
                if best_n is None or d<best_n[0]:best_n=(d,x,y)
                if best_s is None or s<best_s[0]:best_s=(s,x,y)
        return best_n,best_s
    export(search,get,meta)
def export(search, get, meta):
    import csv
    nets_rows = []
    with open('minimum.csv', 'r', encoding='utf-8-sig', newline='') as f:
        for row in csv.DictReader(f):
            board = row['board']
            net = row['net']
            bn, bs = search(board, net, None, None)
            nets_rows.append((row, bn, bs))
    paths_rows = []
    with open('paths47.csv', 'r', encoding='utf-8-sig', newline='') as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            board = row['board']
            net = row['net']
            layer = row['layer']
            net2 = row['net2']
            bn, bs = search(board, net, layer, net2)
            if i == 37:
                assert abs(bn[0] - 2.40) < 1e-5
            g1 = get(board, row['object'], net)
            g2 = get(board, row['neighbour'], net2)
            r1 = meta(board, row['object'], net)[-1]
            r2 = meta(board, row['neighbour'], net2)[-1]
            assert abs(g1.distance(g2) - (r1 + r2) - float(row['trial_mm'])) < 1e-5
            paths_rows.append((row, bn, bs))
    emit("nets52.csv",nets_rows)
    emit("paths.csv",paths_rows)
def emit(filename,rows):
    import csv
    fields=list(rows[0][0].keys()) if rows else []
    out=["original_"+f for f in fields]
    for p in ("n_","s_"):
        out+=[p+"value",p+"obj",p+"type",p+"yobj",p+"ynet",p+"ytype",p+"layer_common"]
    out+=["bs_margin_mm","target_source","actual_worst","requirement","safety_margin","action","status"]
    mn=None
    with open(filename,"w",newline="",encoding="utf-8") as fh:
        w=csv.DictWriter(fh,fieldnames=out)
        w.writeheader()
        for row,bn,bs in rows:
            d={"original_"+k:v for k,v in row.items()}
            for p,(v,x,y) in (("n_",bn),("s_",bs)):
                d[p+"value"]=v
                d[p+"obj"]=x[0]
                d[p+"type"]=x[3]
                d[p+"yobj"]=y[0]
                d[p+"ynet"]=y[1]
                d[p+"ytype"]=y[3]
                d[p+"layer_common"]="".join(sorted(set(x[2])&set(y[2])))
            m=bs[0]-1.50
            d["bs_margin_mm"]=m
            mn=m if mn is None or m<mn else mn
            d["target_source"]="ED004 #11 B2内部情景"
            d["actual_worst"]="UNKNOWN"
            d["requirement"]="UNKNOWN"
            d["safety_margin"]="UNKNOWN"
            xo,yo=bs[1][0],bs[2][0]
            if xo.startswith("J") or yo.startswith("J"):
                act="建议核查连接器/跳线两端对象并确认间距"
            elif bs[1][3]=="pad" and bs[2][3]=="pad":
                act="建议核查焊盘间距并确认设计规则"
            else:
                act="建议核查布线间距并确认设计规则"
            d["action"]=act
            d["status"]="EVT_REQUIRED"
            w.writerow(d)
    print("records:",len(rows),"min_bs_margin_mm:",mn)
main()
