import sys,sqlite3,zipfile,io,hashlib,re,json,pathlib,collections,time
src=pathlib.Path(sys.argv[1])
dst=pathlib.Path(sys.argv[2])
dst.parent.mkdir(parents=True,exist_ok=True)
if dst.exists(): raise FileExistsError(dst)
def q(s):return '"'+s.replace('"','""')+'"'
def sha(v):return hashlib.sha256(v).hexdigest()
expected='f141215aa930ca07fd5146bc69e9cc8ae6580ec37165b12b8e3b2f48f693690b'
t=time.time()
con=sqlite3.connect(dst)
con.execute('pragma journal_mode=OFF');con.execute('pragma synchronous=OFF');con.execute('pragma temp_store=MEMORY');con.execute('pragma cache_size=-131072')
counts={}
with zipfile.ZipFile(src) as z:
 raw=z.read('stock_expanded.bin')
 assert sha(raw)==expected and raw==z.read('memory\\range_0000.bin')
 tables=[n for n in z.namelist() if n.endswith('.tsv')]
 for n in tables:
  table=n[:-4]
  with io.TextIOWrapper(z.open(n),encoding='utf-8',newline='') as f:
   header=f.readline().rstrip('\r\n').split('\t')
   assert len(set(header))==len(header)
   # Numeric quantities use integer affinity; addresses retain exact Ghidra text.
   numeric={'length','body_bytes','operand_index','characters','bytes','size'}
   con.execute('CREATE TABLE '+q(table)+' ('+', '.join(q(h)+(' INTEGER' if h in numeric else ' TEXT') for h in header)+')')
   sql='INSERT INTO '+q(table)+' VALUES ('+','.join('?' for _ in header)+')'
   batch=[];count=0
   for line in f:
    vals=line.rstrip('\r\n').split('\t')
    if len(vals)!=len(header):
     raise ValueError(f'{n} line {count+2} expected {len(header)} columns got {len(vals)}')
    batch.append(vals); count+=1
    if len(batch)==10000:
     con.executemany(sql,batch);batch=[]
   if batch:con.executemany(sql,batch)
   counts[table]=count
   print(f'{table}: {count:,}',flush=True)
 con.execute('CREATE TABLE pseudocode (entry TEXT PRIMARY KEY,name TEXT NOT NULL,status TEXT NOT NULL,pseudocode TEXT NOT NULL)')
 text=z.read('P610_all_functions.c').decode('utf-8').replace('\r\n','\n')
 pattern=re.compile(r'^// STATUS: ([^\n]+)\n// Function: (.*?) at ([0-9a-fA-F]+)\n',re.M)
 matches=list(pattern.finditer(text))
 assert len(matches)==25014
 records=[]
 for i,m in enumerate(matches):
  end=matches[i+1].start() if i+1<len(matches) else len(text)
  records.append((m[3],m[2],m[1],text[m.end():end]))
 con.executemany('INSERT INTO pseudocode VALUES (?,?,?,?)',records)
 counts['pseudocode']=len(records)
 con.execute('CREATE TABLE archive_provenance (key TEXT PRIMARY KEY, value TEXT)')
 con.executemany('INSERT INTO archive_provenance VALUES (?,?)',[
  ('source_filename','P610_Firmware_Export.zip'),
  ('source_archive_sha256',sha(src.read_bytes())),
  ('stock_sha256',expected),
  ('stock_file_size',str(len(raw))),
  ('stock_load_address','00002800'),
  ('notes','Static Ghidra 11.4.2 analysis; C pseudocode approximate, stored references not runtime trace. All TSV values retained including backslash-escaped text. Original archive remains authoritative.'),
 ])
 con.execute('CREATE TABLE firmware_bytes (name TEXT PRIMARY KEY, bytes BLOB)')
 con.execute('INSERT INTO firmware_bytes VALUES (?,?)',('stock_expanded.bin',raw))
 # Build address/relationship indexes, including callers and both cross-reference directions.
 idx={
 'functions':[('entry',),('name',)],
 'function_ranges':[('entry',),('start','end')],
 'instructions':[('address',),('containing_function','address')],
 'xrefs':[('from',),('to',)],
 'calls':[('callsite',),('caller_entry',),('target_address',),('callee_entry',)],
 'defined_data':[('address',)],'defined_strings':[('address',)],'candidate_strings':[('address',)],
 'symbols':[('address',),('name',)],'decompile_status':[('entry',)],'unresolved_calls':[('containing_function',),('instruction_address',)],
 'undefined_ranges':[('start','end')], 'instructions_outside_functions':[('start','end')]
 }
 for table,colslist in idx.items():
  for i,cols in enumerate(colslist):
   con.execute('CREATE INDEX '+q('i_'+table+'_'+str(i))+' ON '+q(table)+' ('+','.join(q(c) for c in cols)+')')
  print('Indexed',table,flush=True)
 con.commit()
 assert counts['functions']==counts['decompile_status']==counts['pseudocode']==25014
 assert con.execute("SELECT count(*) FROM decompile_status WHERE status!='OK'").fetchone()[0]==0
 assert con.execute("SELECT count(*) FROM functions f LEFT JOIN pseudocode p USING(entry) WHERE p.entry IS NULL").fetchone()[0]==0
 assert con.execute("SELECT count(*) FROM pseudocode p LEFT JOIN functions f USING(entry) WHERE f.entry IS NULL").fetchone()[0]==0
 for key in ['000ee0c8','000a0cc8','001c8a6c','001c9180','001c8ef8','002ef654']:
  f=con.execute('SELECT name FROM functions WHERE entry=?',(key,)).fetchone()
  p=con.execute('SELECT length(pseudocode) FROM pseudocode WHERE entry=?',(key,)).fetchone()
  i=con.execute('SELECT bytes_hex FROM instructions WHERE address=?',(key,)).fetchone()
  assert i is not None
  offset=int(key,16)-0x2800
  assert raw[offset:offset+len(bytes.fromhex(i[0]))].hex()==i[0],(key,i)
  print('Anchor',key,'function',f,'C bytes',p,'instruction bytes',i,flush=True)
 # Sample every thousandth independent instruction plus all known anchors.
 # Every instruction address is mapped stock; verify byte encoding wherever in stock.
 n=0;bad=[];excluded=0
 for address,hexbytes in con.execute('SELECT address,bytes_hex FROM instructions'):
  offset=int(address,16)-0x2800
  if offset<0 or offset>=len(raw) or hexbytes.startswith('ERROR:'):
   excluded+=1;continue
  b=bytes.fromhex(hexbytes)
  n+=1
  if b!=raw[offset:offset+len(b)]:
   if len(bad)<10:bad.append((address,hexbytes,raw[offset:offset+len(b)].hex()))
 assert not bad,bad
 print('Instruction bytes independently matched:',n,'excluded',excluded,flush=True)
 assert con.execute('pragma integrity_check').fetchone()[0]=='ok'
 con.close()
 print('INDEX COMPLETE',dst.stat().st_size,'bytes',round(time.time()-t,1),'s',flush=True)
 print(json.dumps(counts,indent=2),flush=True)
 dst.with_name('audit_counts.json').write_text(json.dumps({'counts':counts,'instruction_bytes_verified':n,'excluded':excluded,'sha256':expected},indent=2))
