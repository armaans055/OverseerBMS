import ctypes as c
from pathlib import Path
import os

os.chdir(Path(__file__).resolve().parents[1])
Path('analysis/bench').mkdir(parents=True, exist_ok=True)
lib = c.CDLL('/Applications/KiCad/KiCad.app/Contents/PlugIns/sim/libngspice.dylib')
@c.CFUNCTYPE(c.c_int,c.c_char_p,c.c_int,c.c_void_p)
def log(message,ident,user):
    print(message.decode(errors='replace'))
    return 0

lib.ngSpice_Init(log,None,None,None,None,None,None)
lib.ngSpice_Command(b'source hardware/bench.cir')
