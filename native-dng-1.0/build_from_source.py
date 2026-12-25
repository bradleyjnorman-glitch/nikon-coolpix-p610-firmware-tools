#!/usr/bin/env python3
"""Rebuild the exact tested V10.5 using historical assembly and validated edit journals."""
from patch import *
import subprocess
STAGES=[
 ('v9stage4/build_v9.py','9aec3da898114f020e1ed030c31aa59a7f0ac7b0bea62ed4d75959370e639ccf',[]),
 ('v91/patch_v91.py','b71aba374bec3343761ca1fe75e0c36682a9cddef251e8ab79d34721a51b1034',[]),
 ('v10/reproduction/rebuild.py','355942b443026ba4191d9d1ceb6a1038f4e0484ead8ff92358d93ecdf8201df6',[]),
 ('v101/reproduction/rebuild.py','710cdb5daa9a95dc60d4629893e57cb0878027f1501dfed6af00642e2947f9b8',[]),
 ('v102/reproduction/rebuild.py','22cef3b51f7501838cf97c837ef076ddec5df35aaefc7db1ff1967b6c35be64d',[]),
 ('v103/reproduction/rebuild.py','4e73425e549486f4d61ebb7f5b874cf67609020422c1d7f07d28c59ee847d2c5',[]),
 ('v104/reproduction/rebuild.py','002bded316a4cc70ee114070b1affea88d1be6dcf1d740a83901650f7af3b518',['--verify']),
 ('v105/reproduction/rebuild.py',FINAL,['--verify'])]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('stock',type=Path)
    p.add_argument('--output',type=Path,default=ROOT/'output/firmware/firmware.bin')
    p.add_argument('--prelinked',action='store_true',help='Use supplied new code blocks; no assembler dependencies')
    a=p.parse_args()
    require(__debug__,'Do not use Python -O or PYTHONOPTIMIZE')
    require(a.stock.resolve()!=a.output.resolve(),'Input and output must differ')
    require(sha(a.stock.read_bytes())==STOCK,'Exact stock firmware required')
    with tempfile.TemporaryDirectory(prefix='p610-build-') as tmp:
        src=a.stock.resolve()
        for i,(script,expected,args) in enumerate(STAGES):
            if i==0 and a.prelinked: args=['--prelinked']
            dest=Path(tmp)/f'stage-{i}.bin'
            subprocess.run([sys.executable,str(ROOT/script),str(src),str(dest),*args],cwd=ROOT,check=True)
            require(sha(dest.read_bytes())==expected,'Stage SHA-256 mismatch: '+script)
            if i: src.unlink()
            src=dest
        save_verified(a.output,src.read_bytes())
    print('PASS exact tested V10.5',a.output,FINAL,sep='\n')
if __name__=='__main__':
    try: main()
    except (ValueError,OSError,subprocess.CalledProcessError) as exc: sys.exit('ERROR: '+str(exc))
