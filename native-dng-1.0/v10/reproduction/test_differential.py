"""Compare actual final capture continuation with original stock for successful
and filtered cases, same boundary models. Caller-clobbered regs are reported."""
from test_capture import *
candidate=m.ROM;candidate_ro=m.RODATA;stock_ro=(root/'stock/rodata.bin').read_bytes()
cases=[(m.Config(),{}),(m.replace(m.Config(),quality=2),{}),(m.replace(m.Config(),parent_lr=0x2f0000),{}),(m.replace(m.Config(),submode=1),{}),(m.replace(m.Config(),acquisition=-115),{}),(m.Config(),{'wb_pred':0}),(m.Config(),{'wb_flag':1}),(m.Config(),{'toggle':0}),(m.Config(),{'raw_token':2}),(m.Config(),{'raw_token':1})]
for c,f in cases:
 m.ROM=orig;m.RODATA=stock_ro
 stock=Run(c,patched=False,meta_sample=meta,meta_extra=cache,**f)
 m.ROM=candidate;m.RODATA=candidate_ro
 patched=Run(c,meta_sample=meta,meta_extra=cache,**f)
 diffs={k:(hex(x),hex(y)) for k,x,y in zip(m.REG_NAMES,stock.regs,patched.regs) if x!=y}
 assert not(set(diffs)-{'r1','r2','r3','r12'}),diffs
 assert patched.u.mem_read(0x81423f98,16)==stock.u.mem_read(0x81423f98,16)
 if c.quality!=3 or c.parent_lr!=m.Config().parent_lr or c.submode!=0 or c.acquisition!=0 or f.get('toggle')==0 or f.get('raw_token',5)!=5:assert not patched.data
 print('PASS stock continuation ABI/cache',c.quality,hex(c.parent_lr),c.submode,c.acquisition,f,'caller-clobbered differences',diffs,flush=True)
