"""Non-executing envelope parser. A syntactic pass never authorizes host execution."""
import ast,io,re,sys,tokenize
START, END = '# RC007_PY','# END_RC007'
def need(ok,why):
 if not ok: raise ValueError(why)
def unwrap(s):
 lines=s.strip('\n').splitlines()
 need(lines,'empty')
 match=re.fullmatch(r'[ \t]*(`{3,}|~{3,})[ \t]*(python3?|py)?[ \t]*',lines[0],re.I)
 if not match:return s.strip('\n')
 mark=match[1]
 close=r'[ \t]*'+re.escape(mark[0])+'{'+str(len(mark))+r',}[ \t]*'
 need(len(lines)>2 and [i for i,l in enumerate(lines) if re.fullmatch(close,l)]==[len(lines)-1],'ambiguous or incomplete fence')
 return '\n'.join(lines[1:-1])
def extract(raw,finish):
 need(finish=='stop','truncated or abnormal finish')
 text=raw.decode('utf8')
 need(len(text)<=200000 and all(c in '\t\r\n' or (ord(c)>=32 and ord(c)!=127) for c in text),'length/control')
 need(not any(b in text.lower() for b in ["<tool", "</tool", "tool_call", "toolcall", "dsml", "｜", "|tool", "function_call", "invoke name", "antml"]),'tool marker')
 need(text.count(START)==text.count(END)==1,'marker count')
 lines=unwrap(text.replace('\r\n','\n').replace('\r','\n').strip()).split('\n')
 need(lines[0].strip()==START and lines[-1].strip()==END,'missing envelope')
 src=unwrap('\n'.join(lines[1:-1]))+'\n'
 # Preserve literal Markdown embedded in Python strings (034). Reject second blocks.
 for t in tokenize.generate_tokens(io.StringIO(src).readline):
  need(tokenize.tok_name[t.type] in ("STRING","FSTRING_MIDDLE") or not re.search(r'`{3,}|~{3,}',t.string),'stray fence')
 tree=ast.parse(src)
 need(tree.body,'empty')
 compile(tree,'<input>','exec')
 for n in ast.walk(tree):
  if isinstance(n,(ast.Import,ast.ImportFrom)):
   for name in ([n.module] if isinstance(n,ast.ImportFrom) else [i.name for i in n.names]):
    need((name or '').split('.')[0] not in {'socket','http','requests','urllib','ftplib','ctypes','paramiko','pty','telnetlib','webbrowser','pickle','marshal'},'unsafe import')
  if isinstance(n,ast.Call):
   name=getattr(n.func,'id',getattr(n.func,'attr',''))
   need(name not in {'eval','exec','__import__','system','popen','fork','execv','execve','rmtree','removedirs','setuid','kill','killpg','Popen'},'unsafe operation')
   if name in ('run','call','check_call','check_output'):
    need(n.args and isinstance(n.args[0],(ast.List,ast.Tuple)) and n.args[0].elts and getattr(n.args[0].elts[0],'value',None) in ('git','ngspice','python3','kicad-cli','g++','/work/router','./router','gcc','pdftotext') and not any(k.arg in ('shell','executable','preexec_fn') for k in n.keywords),'unsafe process')
 return src
if __name__=='__main__':
 try:
  _,path,finish,mode=sys.argv
  need(mode=='stdout','mode')
  with open(path,'rb') as f: data=f.read(800001)
  sys.stdout.write(extract(data,finish))
 except Exception as e:
  print(type(e).__name__,str(e)[:160],file=sys.stderr);sys.exit(42)
