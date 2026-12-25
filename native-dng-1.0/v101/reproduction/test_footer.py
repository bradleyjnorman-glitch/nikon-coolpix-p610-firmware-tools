from test_capture import *
for short in (8,-4,0):
 r=Run(meta_sample=meta,meta_extra=cache,footer=short)
 assert len(r.data)==1024+m.FULL_SIZE+max(0,short)
 assert r.footer and r.handle is None and not r.lockset and not r.allocated
 print('PASS optional timing footer fault without damaging complete Bayer strip',short,flush=True)
