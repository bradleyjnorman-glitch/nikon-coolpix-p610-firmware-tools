"""Recover stock rodata from exact Nikon v1.3 container, no firmware edits."""
from pathlib import Path
import sys,hashlib,struct
from container_codec import decode,parse
# Use only the pure codec's actual function definitions (avoid importing emulation).
import ast
src=ast.parse(Path(__file__).with_name('P610_NativeDNG_Build.py').read_text())
selected=[n for n in src.body if isinstance(n,ast.FunctionDef) and n.name in ('parse_tokens','decompress')]
exec(compile(ast.Module(body=selected,type_ignores=[]),'<pure decoder>','exec'))
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()=='0c77d166e3002ad0661b5212762a8de3088f4c234cb91665c0a589687ceba9ed'
m=parse(decode(raw))[0][0]['payload']
size,packed=struct.unpack_from('<I',m,0x1100)[0],struct.unpack_from('<I',m,0x122c)[0]
r=decompress(m[0x40b800:0x40b800+packed],size)
assert hashlib.sha256(r).hexdigest()=='2c517aa96e5ee32fb2eb252fbce4045f94d5f177ba9b042c7075a56bf80a4533'
out=Path(sys.argv[2]);out.parent.mkdir(parents=True,exist_ok=True)
with out.open('xb') as f:f.write(r)
print('exact stock rodata PASS',len(r))
