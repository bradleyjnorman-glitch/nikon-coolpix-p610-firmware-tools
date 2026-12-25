#!/usr/bin/env python3
"""P610 Full RAW -- offline ARM integration test, NOT an installer.
Usage: python P610_FullRAW_Emulation.py /path/P610_v1.3_expanded.bin
Requires unicorn==2.1.4, keystone-engine==0.9.2, capstone==5.0.9.
No firmware writes, packer, USB, SD, or physical I/O. In-memory detour only.
Stock ARM followup, geometry, priority wrapper and lock-release routines execute.
Opaque RTOS primitives and filesystem API are explicitly modelled, not executed.
"""
import hashlib, re, struct, sys, unittest
from pathlib import Path
from collections import Counter
from dataclasses import dataclass, replace
from unicorn import Uc, UC_ARCH_ARM, UC_MODE_ARM, UC_MODE_LITTLE_ENDIAN, UC_HOOK_CODE, UC_HOOK_MEM_INVALID, UC_HOOK_MEM_WRITE
from unicorn.arm_const import *
from keystone import Ks, KS_ARCH_ARM, KS_MODE_ARM, KS_MODE_LITTLE_ENDIAN
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
import P610_Phase3_Offline_Transaction_Harness as p3

BASE = 0x2800
HOOK = 0x00cc3a20 # candidate VA; emulator only
ENTRY, RESUME = 0x147e60, 0x147e6c
S = 0x81010000
REQ, NESTED, WORD_PTR = S+0xfa8, S+0x710, S+0x530
QUEUE, QSTATE = 0x8143a1fc, 0x8143e140
OWNER, WAITER = 0x815508f8, 0x81550900
POOL, WORKER = 0x81488368, 0x814128c4
CURRENT, SELECTED, MOUNT = 0x80d31400, 0x8145fb74, 0x81546558+0x5c4
MODE = 0x81407640
SLOT, WORD = 0x04000000, 0x01000000
SAMPLE_ADDR = 0x40000000+SLOT
FULL_SIZE, CHUNK = p3.FULL, 65536
FALLBACK_CHUNK=16384
HEAP_RAW=0x81662444
HEAP_ALIGNED=(HEAP_RAW+31)&~31
HEADER_SIZE = 1024
CLOCK=0x815283b0
PERIOD=0x7d000000
# Stock ITCM bytes at 0x198..0x1bc, copied/verified by native test script.
IRQ_NATIVE=bytes.fromhex('00200fe1801082e3c00002e201f021e11eff2fe100100fe1c010c1e3000081e100f021e11eff2fe1')

from layout import layout
EXTENSION, LOC, MARKER_VA, MAIN_HELPERS = layout()
PREFIX_VA, SWAP_VA, NAME_VA=0x6bf540, LOC['SWAP_HELPER'],LOC['NAME_HELPER']
PREFIX = Path(__file__).with_name("DNG_header_prefix.bin").read_bytes()
HEADER = PREFIX.ljust(HEADER_SIZE,b"\0")
assert len(PREFIX)==648
NCHUNKS = (FULL_SIZE+CHUNK-1)//CHUNK
# Each chunk has a different test pattern, so duplication or reordering fails.
PAYLOAD = b''.join(bytes([i])+bytes((j+i)%256 for j in range(255)) for i in range(256))
PAYLOAD = (PAYLOAD*(FULL_SIZE//len(PAYLOAD)+1))[:FULL_SIZE]
SNAPSHOT_WORDS=[(WORKER+0x134,1111),(WORKER+0x13c,2222),(WORKER+0x144,3333),(WORKER+0x50,4),(WORKER+0x74,4444),(WORKER+0x1dc,5555),(0x81407118,6666)]
SNAPSHOT=b'P6M5'+struct.pack('<7I',*(v for a,v in SNAPSHOT_WORDS))
DIAG_HEADER=HEADER
def full_header():return DIAG_HEADER
def swapped(data):
    out=bytearray(len(data));out[0::4]=data[3::4];out[1::4]=data[2::4];out[2::4]=data[1::4];out[3::4]=data[0::4];return bytes(out)
REGS = [UC_ARM_REG_R0, UC_ARM_REG_R1, UC_ARM_REG_R2, UC_ARM_REG_R3,
        UC_ARM_REG_R4, UC_ARM_REG_R5, UC_ARM_REG_R6, UC_ARM_REG_R7,
        UC_ARM_REG_R8, UC_ARM_REG_R9, UC_ARM_REG_R10, UC_ARM_REG_R11,
        UC_ARM_REG_R12, UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_CPSR]
REG_NAMES = ['r'+str(i) for i in range(13)]+['sp','lr','cpsr']
SOURCE = Path(__file__).with_name('P610_NativeDNG_Hook.S')
KS = Ks(KS_ARCH_ARM, KS_MODE_ARM|KS_MODE_LITTLE_ENDIAN)
ROM = CODE = DETOUR = SWAP = NAME = None
RODATA=Path(__file__).resolve().parents[1].joinpath("stock/rodata.bin").read_bytes()

def assemble():
    src = re.sub(r'/\*.*?\*/', '', SOURCE.read_text(), flags=re.S)
    for k,v in LOC.items():src=src.replace(k,hex(v))
    core = bytes(KS.asm(src, HOOK)[0])+MAIN_HELPERS
    swap = bytes(KS.asm((SOURCE.parent/'P610_NativeDNG_Swap.S').read_text().split('*/',1)[1], SWAP_VA)[0])
    assert len(core)<=SWAP_VA-HOOK and SWAP_VA+len(swap)<=0xcc4000
    blob = core.ljust(SWAP_VA-HOOK,b'\0')+swap
    assert FULL_SIZE%16==CHUNK%16==FALLBACK_CHUNK%16==0
    detour = bytes(KS.asm(f'b {HOOK:#x}',ENTRY)[0])
    md = Cs(CS_ARCH_ARM,CS_MODE_ARM)
    assert [(i.mnemonic,i.op_str) for i in md.disasm(detour,ENTRY)] == [('b',f'#{HOOK:#x}')]
    # confirm displaced calls, native branch targets and MSR are actually encoded
    first = list(md.disasm(blob[:16],HOOK))
    assert first[1].mnemonic=='bl' and first[1].op_str=='#0x144810'
    assert first[2].mnemonic=='mov' and first[2].op_str=='r0, r5'
    assert first[3].mnemonic=='bl' and first[3].op_str=='#0x147a94'
    assert any(i.mnemonic=='b' and i.op_str=='#0x147e6c' for i in md.disasm(blob,HOOK))
    return blob,detour

def helpers():
    swap=bytes(KS.asm((SOURCE.parent/'P610_NativeDNG_Swap.S').read_text().split('*/',1)[1],SWAP_VA)[0])
    return swap, EXTENSION[NAME_VA-PREFIX_VA:LOC['BUFFER_HELPER']-PREFIX_VA]
def u32(v): return v & 0xffffffff
@dataclass(frozen=True)
class Config:
    quality: int=3
    parent_lr: int=0x2f5544
    submode: int=0
    acquisition: int=0
    request: int=REQ
    nested: int=NESTED
    word_ptr: int=WORD_PTR
    word: int=WORD
    request_word0: int=WORD
    request_word1: int=WORD
    worker0: int=WORD
    worker1: int=WORD
    format: int=0
    pool_mode: int=3
    slot: int=SLOT
    capacity: int=p3.SLAB
    low: int=0x10000000
    high: int=p3.POOL_MAX
    geometry_mode: int=0
    queue: int=0
    qstate: int=0
    current: int=0xb
    selected: int=0xb
    mounted: int=0x123
    sd_count: int=1
    sd_max: int=1
    tid: int=0x2e
    owner: int=0
    depth: int=0
    waiter: int=0
    controller_mode: int=0
    cpsr: int=0x60000013
    counter: int=3387
    file_count: int=1
    folder_count: int=1
    reset_state: int=0
    folder_state: int=0
    prefix_mode: int=0
    desired_dir: int=100

class Run:
    def __init__(self,c=Config(),patched=True,**faults):
        self.u=Uc(UC_ARCH_ARM,UC_MODE_ARM|UC_MODE_LITTLE_ENDIAN)
        self.u.ctl_set_cpu_model(UC_CPU_ARM_926)
        assert self.u.ctl_get_cpu_model()==UC_CPU_ARM_926
        self.c=c; self.f=faults; self.events=[]; self.lockset=set()
        self.priority=False; self.handle=None; self.data=bytearray()
        self.sample_reads=0; self.low_sp=S; self.invalid=None
        self.allocated=False; self.chunk=FALLBACK_CHUNK if faults.get("alloc_fail") else (65536 if faults.get("alloc_128_fail") else 131072)
        self.stage=((S-168-0x4000)&~31) if faults.get("alloc_fail") else HEAP_ALIGNED
        self.max_steps=0; self.patched=patched; self.stopped=False
        self.owner_writes=[]; self.waiter_writes=[]; self.native_writes=[]
        self.u.mem_map(0,0x6c0000)
        self.u.mem_write(BASE,ROM)
        self.u.mem_write(0x198,IRQ_NATIVE)
        self.swap_call=None
        self.clock_ms=faults.get("clock_start",PERIOD-5)
        self.elapsed_repack=0;self.elapsed_write=0;self.footer=None;self.ticks=0
        self.u.mem_map(0x6c0000,0x608000)
        self.u.mem_write(0x6bf800,RODATA)
        if patched:
            self.u.mem_write(HOOK,CODE)
            self.u.mem_write(ENTRY,DETOUR)
            self.u.mem_write(PREFIX_VA,EXTENSION)
            self.u.mem_map(HEAP_RAW&~0xfff,0x21000)
        self.u.mem_map(0x81000000,0x20000)
        self.u.mem_map(0x81400000,0x200000)
        self.u.mem_map(0x80d31000,0x1000)
        if patched:
            self.u.mem_map(SAMPLE_ADDR&~0xfff,((SAMPLE_ADDR&0xfff)+len(PAYLOAD)+0xfff)&~0xfff)
            self.u.mem_write(SAMPLE_ADDR,PAYLOAD)
            self.u.mem_protect(SAMPLE_ADDR&~0xfff,((SAMPLE_ADDR&0xfff)+len(PAYLOAD)+0xfff)&~0xfff,1) # read-only
        for a,v in {
          S+0x12c:c.parent_lr, REQ+0x6c:c.nested, NESTED+0x10:c.word_ptr,
          WORD_PTR:c.word, REQ+4:c.request_word0, REQ+8:c.request_word1,
          REQ+0x24:c.format, WORKER+0x310:c.worker0, WORKER+0x314:c.worker1,
          WORKER+0x48:c.controller_mode, POOL:c.pool_mode, POOL+0x2b4:c.slot,
          POOL+0x2b0:c.capacity, POOL+0x348:c.low, POOL+0x34c:c.high,
          MODE:c.geometry_mode, QUEUE:c.queue, CURRENT:c.current,
          MOUNT:c.mounted, OWNER:c.owner, 0x81403510:c.sd_count, 0x81403514:c.sd_max, 0x81447584:c.counter, 0x8144758c:c.file_count, 0x8143dafc:c.folder_count, 0x81447aac:c.folder_state
        }.items(): self.put(a,v)
        self.put(0x8143abd8,c.quality)
        for a,v in SNAPSHOT_WORDS: self.put(a,v)
        if "meta_sample" in faults:
            for (a,_),v in zip(SNAPSHOT_WORDS,faults["meta_sample"]):self.put(a,v)
            for a,v in faults.get("meta_extra",[]):self.put(a,v)
        self.put(0x81520543,c.reset_state,1);self.put(0x8151fb5a,c.prefix_mode,1)
        self.put(0x8143f414+0x24,c.desired_dir,2)
        self.folder=faults.get('folder_name',b'100NIKON')
        self.u.mem_write(0x8143abd4+0x60,self.folder)
        self.u.mem_write(0x815205bd,faults.get('folder_suffix',b'NIKON'))
        self.put(QSTATE,c.qstate,1); self.put(SELECTED,c.selected,1); self.put(OWNER+4,c.depth,1)
        if 1<=c.tid<=0x78: self.put(WAITER+4*c.tid,c.waiter)
        self.u.reg_write(UC_ARM_REG_CPSR,c.cpsr)
        for i,r in enumerate(REGS[:13]): self.u.reg_write(r,0x11110000+i*0x101)
        self.u.reg_write(UC_ARM_REG_R0,u32(c.acquisition))
        self.u.reg_write(UC_ARM_REG_R4,c.request)
        self.u.reg_write(UC_ARM_REG_R5,c.submode)
        self.u.reg_write(UC_ARM_REG_SP,S)
        self.u.reg_write(UC_ARM_REG_LR,0x147e60)
        # Exclude only the native swap loop from Python code callbacks for speed;
        # all its actual ARM instructions still execute under the instruction budget.
        self.u.hook_add(UC_HOOK_CODE,self.step,begin=0,end=0x6bf7ff)
        self.u.hook_add(UC_HOOK_CODE,self.step,begin=HOOK,end=SWAP_VA-1)
        self.u.hook_add(UC_HOOK_MEM_INVALID,self.bad_memory)
        # Watch all globals and high/low stack outside the aligned staging buffer.
        self.u.hook_add(UC_HOOK_MEM_WRITE,self.watch_write,begin=0x81400000,end=0x815fffff)
        self.u.hook_add(UC_HOOK_MEM_WRITE,self.watch_write,begin=0x81000000,end=S-0x5000)
        self.u.hook_add(UC_HOOK_MEM_WRITE,self.watch_write,begin=S-0x80,end=0x8101ffff)
        self.u.emu_start(ENTRY,0,timeout=30_000_000,count=80_000_000)
        assert self.stopped, f'no stock continuation: pc={self.u.reg_read(UC_ARM_REG_PC):x}'
        assert not self.invalid,self.invalid
        self.regs=tuple(self.u.reg_read(r) for r in REGS)
        self.outcome=None  # V3 removed emulator-only outcome slot; V4 compares actual effects to V3
    def put(self,a,v,n=4): self.u.mem_write(a,u32(v).to_bytes(4,'little')[:n])
    def get(self,a,n=4): return int.from_bytes(self.u.mem_read(a,n),'little')
    def args(self): return tuple(self.u.reg_read(r) for r in REGS[:4])
    def ret(self,r=0):
        # Model ABI caller-clobbers: flags, r1-r3 and r12 deliberately disturbed.
        for i,reg in enumerate([UC_ARM_REG_R1,UC_ARM_REG_R2,UC_ARM_REG_R3,UC_ARM_REG_R12]):
            self.u.reg_write(reg,0xdecaf000+i)
        self.u.reg_write(UC_ARM_REG_CPSR,(self.u.reg_read(UC_ARM_REG_CPSR)&0x0fffffff)|0xa0000000)
        self.u.reg_write(UC_ARM_REG_R0,u32(r))
        self.u.reg_write(UC_ARM_REG_PC,self.u.reg_read(UC_ARM_REG_LR))
    def path(self,p): return bytes(self.u.mem_read(p,32)).split(b'\0')[0]
    def bad_memory(self,uc,access,address,size,value,user):
        self.invalid=(access,address,size); return False
    def watch_write(self,uc,access,address,size,value,user):
        self.native_writes.append((address,size,value))
        if S-0x1000<=address and address+size<=S:
            return
        if address==0x8142a93c and size==4: # native stock followup 1A347C
            return
        if (address,size) in ((OWNER,4),(OWNER+4,1)):self.owner_writes.append((address,size,value));return
        if 1<=self.c.tid<=0x78 and address==WAITER+4*self.c.tid and size==4:
            self.waiter_writes.append((address,size,value));return
        raise AssertionError(f"unexpected native write: {address:#x} {size} {value:#x}")
    def swap_tick(self,uc,a,size,user):
        assert self.patched
        # Synthetic time only; actual ARM byte reversal still runs.
        n=self.u.reg_read(UC_ARM_REG_R2)
        dt=(n+16383)//16384
        self.clock_ms+=dt;self.elapsed_repack+=dt
    def step(self,uc,a,size,user):
        self.max_steps+=1
        self.low_sp=min(self.low_sp,uc.reg_read(UC_ARM_REG_SP))
        x,y,z,w=self.args()
        if a==self.swap_call:
            self.swap_tick(uc,a,size,user)
        if a==0x17d88:
            # Feed stock clock state, then execute *actual* 17D88, 6954
            # and low ITCM IRQ lock/unlock. Clock begins near rollover.
            ms=self.clock_ms%PERIOD; self.ticks+=1
            self.put(CLOCK,ms%1000,2);self.put(CLOCK+4,ms//1000)
            return
        if a==RESUME:
            self.events.append('stock:147e6c'); self.stopped=True; uc.emu_stop(); return
        if a in (0x144810,0x147a94):
            self.events.append(f'stock:{a:x}')
            assert x==u32(self.c.acquisition if a==0x144810 else self.c.submode)
            return # execute actual original wrappers
        if a in (0x1a2c00,0x1a2fd0): # opaque acquisition followup dependencies only
            self.ret(0x42); return
        if a==0x4a68: # stock priority wrapper ultimately invokes this entry
            assert x==0
            if y==13:
                assert not self.priority
                self.priority=True; self.events.append('priority:enter')
            else:
                assert y==5 and self.priority
                self.priority=False; self.events.append('priority:restore')
            self.ret(); return
        if a==0x4578:
            assert y==0
            self.put(x+0x1c,5,2);self.ret();return
        if a==0x4e00:
            if not self.f.get('task_id_unwritten'): self.put(x,self.c.tid)
            self.ret();return
        if a==0x6e4:
            assert x in (0x109,0x110)
            self.events.append(f'poll:{x:x}')
            if x==0x109:
                assert self.priority and self.get(WAITER+4*self.c.tid)==1
            else:
                assert self.lockset=={0x109}
                assert (self.get(OWNER),self.get(OWNER+4,1))==(self.c.tid,1)
            if self.f.get(f'busy_{x:x}'):
                self.ret(-0x55);return
            if self.f.get(f'poll_error_{x:x}'):
                self.ret(-44);return
            assert x not in self.lockset
            self.lockset.add(x)
            if x==0x109 and self.f.get('owner_state_race'): self.put(OWNER,0x77)
            if x==0x109 and self.f.get('depth_race'): self.put(OWNER+4,2,1)
            if x==0x109 and self.f.get('waiter_race'): self.put(WAITER+4*self.c.tid,9)
            if x==0x110:
                if self.f.get('queue_changed'): self.put(QUEUE,1)
                if self.f.get('volume_changed'): self.put(CURRENT,0x16)
                if self.f.get('mount_changed'): self.put(MOUNT,-1)
                if self.f.get('sd_busy_after_locks'): self.put(0x81403510,0)
            self.ret();return
        if a==0x728:
            assert x in self.lockset,(x,self.lockset)
            if x==0x109 and not self.f.get('give_error_110'): assert 0x110 not in self.lockset
            self.events.append(f'release:{x:x}')
            if self.f.get(f'give_error_{x:x}'):
                self.ret(-42);return  # NOT recoverable by the hook; model token remains held
            self.lockset.remove(x)
            self.ret();return
        if a==0x5d58: # nonblocking pool allocator boundary (independent native tests)
            assert self.lockset=={0x109,0x110} and self.handle is not None
            assert (x,y)==(S-168+40,1) and z in (0x20020,0x10020)
            self.events.append('allocate')
            if self.f.get('alloc_fail') or (z==0x20020 and self.f.get('alloc_128_fail')):
                self.ret(-10);return
            assert z==self.chunk+32
            assert not self.allocated
            self.allocated=True
            self.put(x,HEAP_RAW);self.ret();return
        if a==0x5f28:
            assert self.allocated and (x,y)==(1,HEAP_RAW)
            self.events.append('free')
            if self.f.get('free_fail'):
                self.ret(-33);return
            self.allocated=False;self.ret();return
        if a in (0x1c8798,0x1c8a6c,0x1c9180,0x1c8ef8):
            assert self.lockset=={0x109,0x110} and not self.priority
        if a==0x1c8798:
            if x==MARKER_VA:
                assert (self.path(x),y,z)==(b'\\RAWOFF.TXT',0x20,0)
                self.events.append('toggle')
                self.ret(self.f.get('toggle',-4));return
            assert (self.path(x),y,z)==(b'\\DCIM\\'+self.folder+f'\\DSCN{self.c.counter+1:04d}.DNG'.encode(),0x20,0)
            self.events.append('probe')
            if self.f.get('sd_busy_after_probe'): self.put(0x81403510,0)
            self.ret(self.f.get('probe',-4));return
        if a==0x1c8a6c:
            assert (self.path(x),y,z)==(b'\\DCIM\\'+self.folder+f'\\DSCN{self.c.counter+1:04d}.DNG'.encode(),0,0)
            assert self.events[-1]=='probe'
            self.events.append('create')
            result=self.f.get('create',1)
            if 1<=result<=11: self.handle=result
            self.ret(result);return
        if a==0x1c9180:
            assert x==self.handle and w==0
            if z==16:
                assert y==self.stage and len(self.data)==HEADER_SIZE+FULL_SIZE
                footer=bytes(self.u.mem_read(y,z))
                magic,total,repack,chunk=struct.unpack('<4sIII',footer)
                assert magic==b'P101' and chunk==self.chunk
                assert repack==self.elapsed_repack and total==self.elapsed_repack+self.elapsed_write
                assert self.footer is None
                self.footer=(total,repack,chunk)
                self.events.append('write:profile')
                val=self.f.get('footer',16)
                self.data+=footer[:min(max(val,0),16)]
                self.ret(val);return
            if z==HEADER_SIZE:
                assert y==self.stage
                if "meta_sample" not in self.f:assert bytes(self.u.mem_read(y,z))==DIAG_HEADER
                kind='header'
            else:
                offset=len(self.data)-HEADER_SIZE
                expected=min(self.chunk-(HEADER_SIZE if offset==0 else 0),FULL_SIZE-offset)
                assert (y,z)==(self.stage,expected),(y,z,offset,expected)
                assert bytes(self.u.mem_read(y,z))==swapped(PAYLOAD[offset:offset+z])
                assert len(self.data)==HEADER_SIZE+offset
                self.sample_reads+=1;kind='sample'
            self.events.append('write:'+kind)
            dt=3 if kind=='header' else (z+8191)//8192
            self.clock_ms+=dt;self.elapsed_write+=dt
            val=self.f.get(kind,z) if kind=='header' or self.sample_reads==self.f.get('fault_at',1) else z
            accepted=min(max(0,val),z) if val>=0 else min(9,z)
            self.data+=self.u.mem_read(y,accepted)
            if kind=='header':
                if self.f.get('late_queue'):self.put(QUEUE,1)
                if self.f.get('late_card'):self.put(MOUNT,-1)
                if self.f.get('late_sd_busy'):self.put(0x81403510,0)
                if self.f.get('late_source'):self.put(WORKER+0x314,1)
                if self.f.get('late_new_surface'):
                    for dest in (WORD_PTR,REQ+4,REQ+8,WORKER+0x310,WORKER+0x314):
                        self.put(dest,WORD+0x200)
                    self.put(POOL+0x2b4,SLOT+0x800)
            if kind=='sample' and self.sample_reads==self.f.get('change_at'):
                if self.f.get('mid_queue'): self.put(QUEUE,1)
                if self.f.get('mid_card'): self.put(MOUNT,-1)
                if self.f.get('mid_sd_busy'): self.put(0x81403510,0)
                if self.f.get('mid_word'): self.put(WORKER+0x314,1)
                if self.f.get('mid_new_surface'):
                    for dest in (WORD_PTR,REQ+4,REQ+8,WORKER+0x310,WORKER+0x314): self.put(dest,WORD+0x200)
                    self.put(POOL+0x2b4,SLOT+0x800)
            self.ret(val);return
        if a==0x1c8ef8:
            assert x==self.handle and y==0
            self.events.append('close')
            result=self.f.get('close',0)
            if not (result==-3 and self.f.get('media_removed')):self.handle=None
            if self.f.get('late_owner_change'):self.put(OWNER,0x77)
            if self.f.get('late_depth_change'):self.put(OWNER+4,2,1)
            self.ret(result);return
        # All other code runs original or assembled ARM instructions.

class TestARM(unittest.TestCase):
    def compare(self,c=Config(),expected=0,**faults):
        run=Run(c,**faults)
        stock=Run(c,patched=False)
        self.assertEqual(dict(zip(REG_NAMES,run.regs)),dict(zip(REG_NAMES,stock.regs)))
        self.assertEqual(run.events[:2],['stock:144810','stock:147a94'])
        self.assertEqual(run.events[-1],'stock:147e6c')
        unresolved=set()
        if faults.get('give_error_110'):unresolved.add(0x110)
        if faults.get('give_error_109') or faults.get('late_owner_change') or faults.get('late_depth_change'):unresolved.add(0x109)
        self.assertEqual(run.lockset,unresolved)
        self.assertFalse(run.priority)
        self.assertEqual(run.allocated,bool(faults.get('free_fail')))
        baseline=BASELINE.Run(BASELINE.Config(**vars(c)),**faults)
        self.assertEqual(run.events,[e for e in baseline.events if e!="write:profile"])
        self.assertEqual(run.regs,baseline.regs)
        expected_bytes=bytes(baseline.data[:HEADER_SIZE+FULL_SIZE])
        expected_bytes=(DIAG_HEADER+expected_bytes[1024:])[:len(expected_bytes)] if expected_bytes else expected_bytes
        self.assertEqual(run.data,expected_bytes)
        self.assertEqual(run.owner_writes,baseline.owner_writes)
        self.assertEqual(run.waiter_writes,baseline.waiter_writes)
        self.assertEqual(run.allocated,baseline.allocated)
        self.assertEqual(run.handle,baseline.handle)
        self.assertEqual(run.lockset,baseline.lockset)
        self.assertEqual(run.sample_reads,baseline.sample_reads)
        self.assertIsNone(run.footer)
        self.assertEqual(run.ticks,0)
        run.outcome=expected # V2's private debug status was removed in V3; no new private status.
        self.assertLessEqual(run.events.count('close'),1)
        self.assertLessEqual(run.events.count('create'),1)
        if 'release:110' in run.events and 'release:109' in run.events:
            self.assertLess(run.events.index('release:110'),run.events.index('release:109'))
        if not any(faults.get(f) for f in ('owner_state_race','depth_race','late_owner_change','late_depth_change')):
            self.assertEqual((run.get(OWNER),run.get(OWNER+4,1)),(c.owner,c.depth))
        if 1<=c.tid<=0x78 and not faults.get('waiter_race'):self.assertEqual(run.get(WAITER+4*c.tid),c.waiter)
        if not faults.get('media_removed'):self.assertIsNone(run.handle)
        return run
    def test_success(self):
        r=self.compare(expected=1)
        self.assertEqual(r.data[:HEADER_SIZE],full_header())
        self.assertEqual(r.data[HEADER_SIZE:HEADER_SIZE+FULL_SIZE],swapped(PAYLOAD))
        self.assertIsNone(r.footer)
        self.assertEqual(r.sample_reads,NCHUNKS)
        self.assertEqual(r.events,['stock:144810','stock:147a94','priority:enter','poll:109','priority:restore','poll:110','toggle','probe','create','allocate','write:header']+['write:sample']*NCHUNKS+['free','close','release:110','release:109','stock:147e6c'])
        if len(sys.argv)==3:Path('emulated_physical_capture.dng').write_bytes(r.data)
        print(f'  success: {len(r.data)} bytes; {r.max_steps} non-swap ARM callbacks including hooked calls; deepest observed SP S-{S-r.low_sp} bytes (stock baseline S-{S-Run(patched=False).low_sp})')
    def test_heap_failure_fallback(self):
        r=self.compare(expected=1,alloc_fail=True)
        self.assertEqual(r.data[:HEADER_SIZE+FULL_SIZE],DIAG_HEADER+swapped(PAYLOAD))
        self.assertIsNone(r.footer)
        self.assertEqual(r.sample_reads,(FULL_SIZE+FALLBACK_CHUNK-1)//FALLBACK_CHUNK)
        self.assertNotIn('free',r.events)
    def test_heap_free_error(self):
        self.compare(expected=10,free_fail=True,header=0)
    def test_raw_off_or_uncertain_marker(self):
        for v in (-5,-3,-8,0):
            r=self.compare(toggle=v)
            self.assertIn('toggle',r.events)
            self.assertNotIn('create',r.events)
            self.assertNotIn('allocate',r.events)
    def test_capture_filter(self):
        for c in (replace(Config(),parent_lr=0x23456),replace(Config(),submode=14),replace(Config(),acquisition=-115)):
            self.assertNotIn('probe',self.compare(c).events)
    def test_initial_storage_guard(self):
        for k,v in [('queue',1),('qstate',2),('current',0x16),('selected',0x16),('mounted',-1),('sd_count',0),('sd_count',2),('sd_count',-1),('sd_max',0),('sd_max',2)]:
            self.assertNotIn('poll:109',self.compare(replace(Config(),**{k:v})).events)
    def test_task_invalid(self):
        for t in (0,1,5,0x2d,0x2f,0x56,0x58,0x78,0x79,0xffffffff):
            self.assertNotIn('poll:109',self.compare(replace(Config(),tid=t)).events)
        self.assertNotIn('poll:109',self.compare(task_id_unwritten=True).events)
    def test_task_boundaries(self):
        for t in (0x2e,0x57):
            self.compare(replace(Config(),tid=t),3,header=0)
    def test_owner_or_waiter_busy(self):
        for k,v in [('owner',9),('depth',1),('waiter',7)]:
            self.assertNotIn('poll:109',self.compare(replace(Config(),**{k:v})).events)
    def test_poll_failures(self):
        for f in ('busy_109','busy_110','poll_error_109','poll_error_110'):
            self.assertNotIn('probe',self.compare(**{f:True}).events)
    def test_lock_races(self):
        for f in ('owner_state_race','depth_race','waiter_race'):
            r=self.compare(**{f:True});self.assertNotIn('poll:110',r.events)
            if f=='owner_state_race': self.assertEqual(r.get(OWNER),0x77)
            if f=='depth_race': self.assertEqual(r.get(OWNER+4,1),2)
            if f=='waiter_race': self.assertEqual(r.get(WAITER+4*0x2e),9)
    def test_storage_recheck(self):
        for f in ('queue_changed','volume_changed','mount_changed','sd_busy_after_locks'):
            self.assertNotIn('probe',self.compare(**{f:True}).events)
    def test_sd_busy_after_probe(self):
        r=self.compare(sd_busy_after_probe=True)
        self.assertIn('probe',r.events)
        self.assertNotIn('create',r.events)
        self.assertEqual(r.sample_reads,0)
    def test_name_probe(self):
        for n in (-5,-3,-8,-9,-14,0,1,11):
            self.assertNotIn('create',self.compare(probe=n).events)
    def test_create_error(self):
        for n in (-7,-8,-14,0,12,0x7fffffff):
            self.assertNotIn('close',self.compare(create=n).events)
    def test_invalid_source(self):
        for kw,status in [
            ({'geometry_mode':2},1),({'geometry_mode':3},1),({'format':1},1),({'pool_mode':13},2),
            ({'word':0},3),({'word':0xffffffff},3),({'worker0':1},3),({'worker1':1},3),({'request_word0':1},3),
            ({'request_word1':1},3),({'slot':SLOT+4},4),({'capacity':1},5),({'capacity':0xffffffff},5),
            ({'low':SLOT+1},5),({'high':0xffffffff},5),({'high':SLOT+1},5),
            ({'request':0xdead0000},6),({'nested':0xdead0000},6),({'word_ptr':0xdead0000},6)
        ]:
            r=self.compare(replace(Config(),**kw),0)
            self.assertEqual(len(r.data),0)
            self.assertNotIn('probe',r.events)
            self.assertEqual(r.sample_reads,0)
    def test_header_error(self):
        for n in (0,12,-9,1025):
            self.assertEqual(self.compare(expected=3,header=n).sample_reads,0)
    def test_late_changes(self):
        for f in ('late_queue','late_card','late_source','late_new_surface','late_sd_busy'):
            r=self.compare(expected=5,**{f:True});self.assertEqual(r.sample_reads,0)
            self.assertEqual(len(r.data),HEADER_SIZE)
    def test_sample_error(self):
        for n in (0,4096,-9,CHUNK+1):
            self.assertEqual(self.compare(expected=4,sample=n).sample_reads,1)
    def test_middle_and_last_chunk_failure(self):
        for idx in (2,NCHUNKS//2,NCHUNKS):
            for n in (-9,):
                r=self.compare(expected=4,sample=n,fault_at=idx)
                self.assertEqual(r.sample_reads,idx)
                self.assertLess(len(r.data),HEADER_SIZE+FULL_SIZE)
    def test_mid_export_guards(self):
        for idx in (1,14):
            for f in ('mid_queue','mid_card','mid_sd_busy','mid_word','mid_new_surface'):
                r=self.compare(expected=5,change_at=idx,**{f:True})
                self.assertEqual(r.sample_reads,idx)
                self.assertEqual(len(r.data),HEADER_SIZE+idx*CHUNK)
    def test_close_failure(self):
        self.compare(expected=6,close=-9,header=0)
        r=self.compare(expected=6,close=-3,media_removed=True,header=0)
        self.assertEqual(r.handle,1)
    def test_unrecoverable_returned_release_fault(self):
        # These are deliberately *not* modelled as successful cleanup.
        self.assertEqual(self.compare(expected=7,give_error_110=True,header=0).lockset,{0x110})
        self.assertEqual(self.compare(expected=8,give_error_109=True,header=0).lockset,{0x109})
        r=self.compare(expected=9,late_owner_change=True,header=0)
        self.assertEqual(r.get(OWNER),0x77);self.assertNotIn('release:109',r.events)
        r=self.compare(expected=9,late_depth_change=True,header=0)
        self.assertEqual(r.get(OWNER+4,1),2);self.assertNotIn('release:109',r.events)
    def test_exact_bookkeeping(self):
        r=self.compare(expected=3,header=0)
        self.assertEqual(r.owner_writes,[(OWNER,4,0x2e),(OWNER+4,1,1),(OWNER,4,0),(OWNER+4,1,0)])
        self.assertEqual(r.waiter_writes,[(WAITER+4*0x2e,4,1),(WAITER+4*0x2e,4,0)])
        for f in ('busy_109','owner_state_race','depth_race'):
            r=self.compare(**{f:True});self.assertEqual(r.owner_writes,[])
            self.assertEqual(r.waiter_writes,[(WAITER+4*0x2e,4,1),(WAITER+4*0x2e,4,0)])
    def test_numbering(self):
        for count in (0,9,99,999,3388,9998):
            r=self.compare(replace(Config(),counter=count),expected=3,header=0)
            self.assertIn('create',r.events)
            self.assertEqual(r.get(0x81447584),count)
        for kw in ({'counter':9999},{'counter':0xffffffff},{'file_count':10000},{'folder_count':200},{'reset_state':1},{'folder_state':2},{'prefix_mode':0xf3},{'desired_dir':101}):
            r=self.compare(replace(Config(),**kw))
            self.assertNotIn('probe',r.events)
    def test_quality_selector(self):
        # Every value other than verified Fine fails closed before taking locks.
        for q in (0,1,2,4,5,6,7,0xffffffff):
            c=replace(Config(),quality=q)
            r=Run(c);stock=Run(c,patched=False)
            self.assertEqual(r.events,['stock:144810','stock:147a94','stock:147e6c'])
            self.assertEqual(r.regs,stock.regs)
            self.assertEqual(r.data,b'')
            self.assertFalse(r.lockset)
            self.assertEqual(r.get(0x8143abd8),q)
        self.compare(expected=3,header=0)
    def test_flags_and_registers(self):
        for flags in (0,0x10000000,0x80000000,0xf0000000,0x08000000):
            self.compare(replace(Config(),cpsr=flags|0x13),3,header=0)
        self.compare(replace(Config(),controller_mode=3),3,header=0)

def load_baseline(path):
    import importlib.util
    spec=importlib.util.spec_from_file_location('P610_V2_baseline',path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=mod
    old_layout=sys.modules['layout']
    layout_spec=importlib.util.spec_from_file_location('layout',path.parent/'layout.py')
    layout_mod=importlib.util.module_from_spec(layout_spec)
    sys.modules['layout']=layout_mod
    layout_spec.loader.exec_module(layout_mod)
    try: spec.loader.exec_module(mod)
    finally: sys.modules['layout']=old_layout
    mod.ROM=ROM
    mod.CODE,mod.DETOUR=mod.assemble()
    assert hashlib.sha256(mod.CODE).hexdigest()=="50898423f6a7f0b9ffc3ae6975ae88052b9b92e03740f102b651c46c92037c3a"
    mod.SWAP,mod.NAME=mod.helpers()
    mod.PAYLOAD=PAYLOAD
    return mod

if __name__=='__main__':
    if len(sys.argv) not in (2,3):sys.exit(__doc__)
    ROM=Path(sys.argv[1]).read_bytes()
    p3.verify_rom(ROM)
    CODE,DETOUR=assemble()
    SWAP,NAME=helpers()
    assert len(CODE)<=1504
    if len(sys.argv)==3:
        capture=Path(sys.argv[2]).read_bytes()
        assert len(capture)==64+FULL_SIZE and hashlib.sha256(capture).hexdigest()=="47c7d97a692baf64bd90dfd17ad146e0083619f5f78ac69cd3fbef49cdc7ce32"
        PAYLOAD=capture[64:]
    BASELINE=load_baseline(Path(__file__).parent.parent/'v5'/'P610_NativeDNG_Emulation.py')
    print(f'ARM926 emulator; candidate-address A32 body: {len(CODE)} bytes; emulated detour @ {ENTRY:#x} -> {HOOK:#x}; SHA256 {hashlib.sha256(CODE).hexdigest()}')
    print('Original ROM remains read-only; no installable firmware or patched image is created.')
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestARM))
    sys.exit(0 if result.wasSuccessful() else 1)
