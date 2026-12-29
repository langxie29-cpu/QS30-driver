import csv
rows=[]
for i in range(16):
    a=(i>>0)&1
    b=(i>>1)&1
    c=(i>>2)&1
    d=(i>>3)&1
    cut=int((not a and not c) or (not b and not d))
    if a+b+c+d==1:
        assert cut==1
    if a==1 and b==1:
        assert cut==0
    rows.append((a,b,c,d,cut))
with open('fault.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['a','b','c','d','cut'])
    w.writerows(rows)
