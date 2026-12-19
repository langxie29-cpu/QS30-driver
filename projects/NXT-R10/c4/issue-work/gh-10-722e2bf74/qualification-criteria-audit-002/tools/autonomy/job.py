from launch import *
name,script,file,verify=sys.argv[1:5]
s=A.relative_to(G).as_posix()
p=script+'.py'
cmd='cd '+s+' && python3 /policy/'+p+' /work/'+file
base=subprocess.check_output(['git','-C',str(G),'rev-parse','HEAD'],text=True).strip()
launch([task(name,[s+'/cad',s+'/evidence/inputs',s+'/evidence/cli']+([s+'/evidence/geometry.json'] if script!='measure' else []),cmd,verify,file.split(),{p:(A/'tools'/p).read_text()})],base)
