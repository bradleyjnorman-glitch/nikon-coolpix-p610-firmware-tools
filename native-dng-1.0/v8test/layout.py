import re
from pathlib import Path
from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM, KS_MODE_THUMB, KS_MODE_LITTLE_ENDIAN
DIR=Path(__file__).parent
BASE=0x6bf540; HOOK=0xcc3a20; SWAP_VA=0xcc3fa8
def asm(src,a,thumb=False):
 k=Ks(KS_ARCH_ARM,(KS_MODE_THUMB if thumb else KS_MODE_ARM)|KS_MODE_LITTLE_ENDIAN)
 return bytes(k.asm(re.sub(r'/\*.*?\*/','',src,flags=re.S),a)[0])
def layout():
 h=(DIR/'DNG_header_prefix.bin').read_bytes()
 p=bytearray()
 for i in range(0,len(h),8):
  q=h[i:i+8];p.append(sum((x!=0)<<j for j,x in enumerate(q)));p.extend(x for x in q if x)
 p+=bytes((-len(p))%4)
 loc={}; mark=0x6bf800; marker=b'\\RAWOFF.TXT\0'
 pieces=(DIR/'P610_DNG_Extra.S').read_text().split('/* SPLIT */')
 for label,src,t in [('HEADER_HELPER',pieces[0],True),('NAME_HELPER',(DIR/'name_thumb.S').read_text(),True),('BUFFER_HELPER',pieces[1],True),('FILL_HELPER',(DIR/'fill_thumb.S').read_text(),True)]:
  loc[label]=BASE+len(p);b=asm(src,loc[label],t);print(label,hex(loc[label]),len(b));p+=b
 loc['MARKER_ADDR']=HOOK;loc['SWAP_HELPER']=SWAP_VA
 # fit extra Thumb blocks into the two existing proven extents; core size independent of branch targets.
 src=(DIR/'P610_NativeDNG_Hook.S').read_text()
 blocks={l:(DIR/f).read_text() for l,f in [('LOCK_HELPER','try_thumb.S'),('SOURCE_HELPER','source_thumb.S'),('META_HELPER','meta_thumb.S')]}
 blocks['PROBE_HELPER']='mov r1,#0x20\nmov r2,#0\nb 0x1c8798'
 dummy=src
 for k,v in {**loc,**{k:HOOK for k in blocks}}.items():dummy=dummy.replace(k,hex(v))
 core_len=len(asm(dummy,HOOK)); print('core',core_len,'first remaining',mark-(BASE+len(p)),'main remaining',SWAP_VA-HOOK-core_len)
 for k,s in blocks.items(): print(k,len(asm(s,HOOK,k!='PROBE_HELPER')))
 p+=bytes(mark-BASE-len(p))
 main=bytearray()
 for k,s in blocks.items():
  loc[k]=HOOK+core_len+len(main);main+=asm(s,loc[k],k!='PROBE_HELPER')
 mark=HOOK+core_len+len(main);loc['MARKER_ADDR']=mark;main+=marker
 print('main end',hex(HOOK+core_len+len(main)), 'limit',hex(SWAP_VA))
 assert HOOK+core_len+len(main)<=SWAP_VA
 return bytes(p),loc,mark,bytes(main)
if __name__=='__main__':layout()
