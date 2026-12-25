#!/usr/bin/env python3
"""P610 v1.3 Phase 3: read-only ROM anchor audit + host-only contract model.

Usage: python P610_Phase3_Offline_Transaction_Harness.py /path/to/P610_v1.3_expanded.bin
No hardware, ARM execution, firmware patching, real filesystem operations or SD I/O.
The mock RTOS/FS implements only the specified contracts; passing tests do not prove
that the real RTOS, storage, acquisition or cache behavior meets those contracts.
"""
import hashlib
import struct
import sys
import unittest
from dataclasses import dataclass, replace
from pathlib import Path

ROM_BASE = 0x2800
ROM_SHA = "f141215aa930ca07fd5146bc69e9cc8ae6580ec37165b12b8e3b2f48f693690b"
# Exact stock bytes from indexed instructions; not addresses to patch.
ANCHORS = {
    0x147C7C:"f0442de9", 0x147C80:"46df4de2", 0x147CC4:"0050a0e1",
    0x147E5C:"b7feffeb", 0x147E60:"6af2ffeb", 0x147E64:"0500a0e1",
    0x147E68:"09ffffeb", 0x147E6C:"9c169fe5", 0x147E74:"6c6094e5",
    0x147E7C:"106096e5", 0x147E88:"006096e5", 0x147A84:"29bb01eb",
    0x147A88:"0000a0e3", 0x2F5540:"cd49f9eb", 0x2F5544:"370000ea",
    0x63763C:"000055e3", 0x637640:"0300001a", 0x637648:"2524e7eb",
    0x6376B4:"000056e3", 0x6376B8:"0300000a",
    0x2A3FAC:"8e90fdeb", 0x2A3FB4:"9183f5eb", 0x2A4020:"001085e5",
    0x2A4028:"0400c5e5", 0x2A4030:"010186e7", 0x2A4034:"6f90fdeb",
    0x2A4164:"001084e5", 0x2A4168:"0010c0e5", 0x2A4170:"6c71f5eb",
    0x1C8890:"200057e3", 0x1C8894:"0400e003", 0x1C8898:"7100000a",
    0x1C8B68:"e81b00eb", 0x1C8C30:"0c009d55", 0x1C92C4:"282300eb",
    0x1C934C:"f92500eb", 0x1C8F20:"0200e003", 0x1C8F70:"261b00eb",
    0x1CFC40:"080084e5", 0x1D1B88:"010153e3", 0x1D1B8C:"0700000a",
    0x1C76C4:"004090e5", 0x2FC3B4:"f79efeeb", 0x2FC3BC:"c510f4eb",
    0x2FCA9C:"9f9dfeeb", 0x2EA124:"400090e5", 0x1B7734:"5c23f9eb",
    0x1B84D4:"d800d4e5",
}
LITERALS = {
    0x2A4118:0x815508F8, 0x2A4114:0x81550900, 0x2FCFA4:0x109,
    0x2FCF7C:0x8143A1FC, 0x2FCF8C:0x8143DB00, 0x1C82B0:0x80D31400,
    0x33BDE8:0x8145FB74, 0x2EA570:0x81488368, 0x2EB4B4:0x1F6E800,
    0x2EB4B8:0x1BE85C00, 0x62C88:4624, 0x62C8C:3470,
}
W, H, BITS = 4624, 3470, 12
STRIDE = W * BITS // 8
FULL = STRIDE * H
ROW_START, ROW_COUNT = 1670, 128
SAMPLE = STRIDE * ROW_COUNT
HEADER = 64
DISK_LIMIT = 0x100000  # reference: stock JPEG single write chunk, not a timing proof
POOL_MIN, POOL_MAX = LITERALS[0x2EB4B4], LITERALS[0x2EB4B8]
SLAB = ((W+16)*(H+13)*BITS//8+0x7ff)&~0x7ff
FILE = r"\P6R00001.BIN"  # root-relative; current and selected card volumes must match
MAGIC = int.from_bytes(b"P6R1","little")

def verify_rom(rom):
    assert len(rom) == 7067486 and hashlib.sha256(rom).hexdigest() == ROM_SHA, "wrong stock image"
    for a,h in ANCHORS.items():
        assert rom[a-ROM_BASE:a-ROM_BASE+4] == bytes.fromhex(h), f"anchor mismatch {a:#x}"
    for a,v in LITERALS.items():
        assert struct.unpack_from("<I",rom,a-ROM_BASE)[0]==v, f"literal mismatch {a:#x}"
    assert HEADER+SAMPLE < DISK_LIMIT and (ROW_START+ROW_COUNT)<=H
    assert FULL <= SLAB and ROW_START%2==0
    print(f"ROM: SHA-256 + {len(ANCHORS)} instruction anchors + {len(LITERALS)} literals verified")

@dataclass(frozen=True)
class Capture:
    # Values expected at stock 0x147E60. Model, not real register/RAM reads.
    parent_lr: int = 0x2F5544
    submode: int = 0
    acquisition_return: int = 0
    format_selector: int = 0
    width: int = W
    height: int = H
    pool_mode: int = 3
    slot: int = 0x04000000  # synthetic legal pool slot; not a proposed fixed camera address
    capacity: int = SLAB
    lower_end: int = 0x10000000
    upper_end: int = POOL_MAX
    word: int = 0x01000000
    worker_word0: int = 0x01000000
    worker_word1: int = 0x01000000
    queue_count: int = 0
    queue_state: int = 0
    volume_selected: int = 0xB
    volume_current: int = 0xB
    # Unresolved real prerequisites, not a claim the binary can read these as one flag.
    volume_mounted: bool = True
    task_id: int = 5

def source_status(c):
    """0 permits sample, otherwise header only. Never dereference a rejected source."""
    if (c.width,c.height,c.format_selector)!=(W,H,0):
        return 1
    if not 3 <= c.pool_mode <= 9:
        return 2
    if not 0<c.word<=0x3fffffff or c.worker_word0!=c.word or c.worker_word1!=c.word:
        return 3
    if c.word*4 != c.slot or c.slot%4 != 0:
        return 4
    if not (POOL_MIN<=c.slot and FULL<=c.capacity and
            c.slot+c.capacity<=c.lower_end<=c.upper_end<=POOL_MAX):
        return 5
    return 0

def make_header(c,s):
    # LE 16 words: metadata, including reasons when no source is read.
    # Status is a pre-read eligibility code, not proof of successful write or close.
    words=(MAGIC,1,s,c.submode,c.acquisition_return,c.pool_mode,c.width,c.height,
           c.format_selector,c.word,c.slot,c.capacity,
           ROW_START if s==0 else 0,ROW_COUNT if s==0 else 0,
           SAMPLE if s==0 else 0,c.worker_word0)
    return struct.pack("<16I",*(x&0xffffffff for x in words))

class Mock:
    """Abstract stock contracts. Failures can be injected at every side effect."""
    def __init__(self, **faults):
        self.f=faults
        self.events=[]
        self.lockset=set()
        self.owner=0
        self.depth=0
        self.priority=False
        self.waiter=False
        self.handle=None
        self.data=bytearray()
        self.created=False
        self.media_invalid_close=False
        self.sample_reads=0
        self.resumed=False
        self.existing_bytes=b"existing"
    def poll(self,id):
        self.events.append(f"poll:{id:x}")
        if self.f.get(f"busy_{id:x}") or id in self.lockset: return False
        self.lockset.add(id)
        return True
    def release(self,id):
        assert id in self.lockset, "unowned release"
        self.lockset.remove(id)
        self.events.append(f"release:{id:x}")
    def take109(self,tid):
        # Sketch of stock priority/owner bookkeeping with a zero-time poll instead of retry.
        assert not self.priority
        self.priority=True
        self.events.append("priority:enter")
        try:
            if self.owner or self.depth or not 1 <= tid <= 0x78:
                return False
            self.waiter=True
            try:
                if not self.poll(0x109): return False
                # If state already inconsistent after taking token, do not alter stock owner fields.
                if self.f.get("owner_state_race"):
                    self.release(0x109)
                    return False
                self.owner=tid
                self.depth=1
                return True
            finally:
                self.waiter=False
        finally:
            self.priority=False
            self.events.append("priority:restore")
    def give109(self,tid):
        assert (self.owner,self.depth)==(tid,1)
        self.owner=self.depth=0
        self.release(0x109)
    def probe(self):
        assert self.lockset=={0x109,0x110}
        self.events.append("probe")
        return self.f.get("probe",-4)
    def create(self):
        assert self.lockset=={0x109,0x110}
        assert self.events[-1]=="probe"
        self.events.append("create")
        r=self.f.get("create",1)
        if 1<=r<=11:
            self.handle=r
            self.created=True
        return r
    def read_sample(self,addr,count,c):
        # Distinct deterministic payload in test, no real camera memory read.
        assert source_status(c)==0 and self.lockset=={0x109,0x110}
        assert addr == 0x40000000+c.slot+ROW_START*STRIDE and count==SAMPLE
        self.sample_reads+=1
        self.events.append("sample-read")
        return bytes(range(256))*(count//256)+bytes(range(count%256))
    def write(self,h,b,kind):
        assert self.handle==h and self.lockset=={0x109,0x110}
        self.events.append("write:"+kind)
        r=self.f.get(kind,len(b))
        # Negative return may occur after partial output; model an example.
        accepted = min(len(b), max(0,r)) if r>=0 else min(9,len(b))
        self.data += b[:accepted]
        return r
    def close(self,h):
        assert self.handle==h and self.lockset=={0x109,0x110}
        self.events.append("close")
        r=self.f.get("close",0)
        if r == -3 and self.f.get("media_removed"):
            # Early invalid-volume branch can fail BEFORE releasing the record.
            self.media_invalid_close=True
        else:
            self.handle=None
        return r
    def followup(self):
        self.events += ["stock:144810","stock:147a94"]
    def resume(self):
        self.resumed=True
        self.events.append("stock:147e6c")

def transaction(c,m):
    """Proposed *diagnostic* in the stock window. All normal returned failures fail open.
    No implementation of actual low-level cancellation: a wedged backend is NOT modeled.
    """
    m.followup()  # model both original calls regardless of eligibility
    try:
        if (c.parent_lr,c.submode,c.acquisition_return)!=(0x2F5544,0,0):
            return "skip-capture"
        if c.queue_count!=0 or c.queue_state!=0 or not 1<=c.task_id<=0x78:
            return "skip-busy"
        if (c.volume_current,c.volume_selected)!=(0xB,0xB) or not c.volume_mounted:
            return "skip-volume"
        if not m.take109(c.task_id): return "skip-109"
        try:
            if not m.poll(0x110): return "skip-110"
            try:
                # A race with a pending JPEG or changed volume is a skip, not wait.
                if m.f.get("queue_changed") or m.f.get("volume_changed"):
                    return "skip-recheck"
                if m.probe()!=-4: return "skip-name"
                h=m.create()
                if not 1<=h<=11: return "skip-create"
                result="header-only"
                s=source_status(c)
                try:
                    header=make_header(c,s)
                    if m.write(h,header,"header")!=HEADER:
                        result="header-error"
                    elif s==0:
                        data=m.read_sample(0x40000000+c.slot+ROW_START*STRIDE,SAMPLE,c)
                        result="sample-ok" if m.write(h,data,"sample")==SAMPLE else "sample-error"
                finally:
                    if m.close(h)!=0:
                        result="close-error"
                return result
            finally:
                m.release(0x110)
        finally:
            m.give109(c.task_id)
    finally:
        m.resume()

class TestContract(unittest.TestCase):
    def execute(self,c=Capture(),expected="sample-ok",**faults):
        m=Mock(**faults)
        self.assertEqual(transaction(c,m),expected)
        self.assertTrue(m.resumed)
        self.assertEqual(m.events[:2],["stock:144810","stock:147a94"])
        self.assertEqual(m.events[-1],"stock:147e6c")
        self.assertEqual(m.lockset,set())
        self.assertEqual((m.owner,m.depth,m.priority,m.waiter),(0,0,False,False))
        if not m.media_invalid_close: self.assertIsNone(m.handle)
        self.assertLessEqual(m.events.count("close"),1)
        self.assertLessEqual(m.events.count("create"),1)
        if "release:110" in m.events:
            self.assertLess(m.events.index("release:110"),m.events.index("release:109"))
        return m
    def test_success(self):
        m=self.execute()
        self.assertEqual(len(m.data),HEADER+SAMPLE)
        self.assertEqual(m.data[:4],b"P6R1")
        self.assertEqual(struct.unpack_from("<I",m.data,56)[0],SAMPLE)
        self.assertEqual(m.data[HEADER:HEADER+256],bytes(range(256)))
        self.assertEqual(m.sample_reads,1)
    def test_capture_filter(self):
        for c in [replace(Capture(),parent_lr=0),replace(Capture(),submode=14),
                  replace(Capture(),acquisition_return=-115)]:
            self.assertFalse(self.execute(c,"skip-capture").created)
    def test_queue(self):
        for c in [replace(Capture(),queue_count=1),replace(Capture(),queue_state=2),
                  replace(Capture(),task_id=0),replace(Capture(),task_id=0x79)]:
            self.assertFalse(self.execute(c,"skip-busy").created)
    def test_wrong_volume(self):
        for c in [replace(Capture(),volume_current=0x16),replace(Capture(),volume_selected=0x16),
                  replace(Capture(),volume_mounted=False)]:
            self.assertFalse(self.execute(c,"skip-volume").created)
    def test_busy109(self):
        self.assertNotIn("probe",self.execute(expected="skip-109",busy_109=True).events)
    def test_busy110(self):
        self.assertNotIn("create",self.execute(expected="skip-110",busy_110=True).events)
    def test_owner_race(self):
        self.assertFalse(self.execute(expected="skip-109",owner_state_race=True).created)
    def test_recheck(self):
        for kw in ["queue_changed","volume_changed"]:
            self.assertFalse(self.execute(expected="skip-recheck",**{kw:True}).created)
    def test_name_probe(self):
        for r in [-5,-3,-8,-9,-14,0,1,11]:
            m=self.execute(expected="skip-name",probe=r)
            self.assertFalse(m.created)
            self.assertEqual(m.existing_bytes,b"existing")
    def test_create_error(self):
        for r in [-7,-8,-14,0,12]:
            self.assertNotIn("close",self.execute(expected="skip-create",create=r).events)
    def test_invalid_source_header_only(self):
        for c in [replace(Capture(),width=4608),replace(Capture(),height=3456),
                  replace(Capture(),format_selector=1),replace(Capture(),pool_mode=13),
                  replace(Capture(),word=0),replace(Capture(),word=0xffffffff),
                  replace(Capture(),worker_word0=1),replace(Capture(),slot=0x4001004),
                  replace(Capture(),capacity=1),replace(Capture(),lower_end=0x4000001)]:
            m=self.execute(c,"header-only")
            self.assertEqual(len(m.data),HEADER)
            self.assertNotEqual(struct.unpack_from("<I",m.data,8)[0],0)
            self.assertEqual(m.sample_reads,0)
    def test_header_fail(self):
        for r in [0,12,-9,65]:
            self.assertFalse(self.execute(expected="header-error",header=r).sample_reads)
    def test_sample_fail(self):
        for r in [0,4096,-9,SAMPLE+1]:
            self.assertIn("close",self.execute(expected="sample-error",sample=r).events)
    def test_close_flush_error(self):
        self.assertIsNone(self.execute(expected="close-error",close=-9).handle)
    def test_card_removed_close(self):
        m=self.execute(expected="close-error",close=-3,media_removed=True)
        self.assertTrue(m.media_invalid_close)
        self.assertEqual(m.handle,1) # recorded unresolved stock cleanup dependency; no retry
    def test_header_fields(self):
        h=make_header(Capture(),0)
        self.assertEqual(len(h),64)
        self.assertEqual(struct.unpack("<16I",h)[12:15],(ROW_START,ROW_COUNT,SAMPLE))
    def test_size(self):
        self.assertEqual((FULL,STRIDE,SLAB,SAMPLE),(24067920,6936,24242176,887808))
        self.assertLess(HEADER+SAMPLE,DISK_LIMIT)
    def test_stock_continuation_even_on_no_file(self):
        m=self.execute(expected="skip-name",probe=-5)
        self.assertEqual(m.events[-1],"stock:147e6c")

if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit(__doc__)
    verify_rom(Path(sys.argv[1]).read_bytes())
    print(f"Diagnostic file: {HEADER+SAMPLE:,} bytes; sample {ROW_COUNT} rows, starting row {ROW_START}; full frame {FULL:,} bytes")
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestContract))
    sys.exit(0 if result.wasSuccessful() else 1)
