from pathlib import Path as P
q=P('QUEUE').read_text().splitlines()
n=P('source/repair/notes.txt').read_text().splitlines()
plan=P('source/repair/plan.tsv').read_text().splitlines()
assert len(n)==len(q)==len(plan)==21
for i,line in enumerate(q):
 t,b,g,files=line.split('|')
 for f in files.split():assert (P('handoff')/f).is_file()
 assert int(plan[i].split()[0])==i+1
