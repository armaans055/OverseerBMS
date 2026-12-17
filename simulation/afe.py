import ctypes as c
from pathlib import Path
import os

os.chdir(Path(__file__).resolve().parents[1])
lib = c.CDLL('/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/libngspice.dylib')
@c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
def log(message,ident,user):
    print(message.decode(errors='replace'))
    return 0

lib.ngSpice_Init(log,None,None,None,None,None,None)
import sys
for cm in ("analog","spice2poly","table","xtradev","xtraevt","digital","tlines"):
    lib.ngSpice_Command(f"codemodel /Applications/KiCad/KiCad.app/Contents/PlugIns/sim/ngspice/{cm}.cm".encode())
lib.ngSpice_Command(b"set ngbehavior=psa")
lib.ngSpice_Command(("source "+(sys.argv[1] if len(sys.argv)>1 else "hardware/afe/bench.cir")).encode())
