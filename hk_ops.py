# -*- coding: utf-8 -*-
"""Motor OpenSees de Hekatan OpenSees, con la MISMA interfaz que openseespy (`ops.node(...)`, `ops.element(...)`, ...).

    import hk_ops as ops          # en vez de  import openseespy.opensees as ops

OpenSees NO viene incluido en Hekatan OpenSees: cada usuario lo obtiene de la fuente oficial
(github.com/OpenSees/OpenSees, opensees.berkeley.edu) y acepta su licencia. El motor se busca en este orden:

  (a) dll         una OpenSees.dll compilada del código oficial: HK_OPENSEES_DLL, test/OpenSees.dll o la ruta .dll configurada.
                  Se carga en un intérprete Tcl (tkinter) y cada llamada se vuelve una orden Tcl (`node 1 0.0 0.0`).
                  HK_OPENSEES_DLL="" (definida y vacía) (o "ninguno") desactiva esta opción; HK_OPENSEES_PY=0 desactiva la (b).
  (b) openseespy  `pip install openseespy` hecho por el usuario. Para correr los guiones .tcl se arma un Tcl puente
                  (tkinter) donde cada comando de OpenSees llama a la función de openseespy del mismo nombre.
  (c) exe         OpenSees.exe oficial: HK_OPENSEES_EXE, la ruta .exe configurada en la app o el PATH. Solo corre guiones
                  .tcl completos (oscalc.run_opensees lo lanza como proceso); no hay llamadas sueltas desde Python.

La ruta configurada se guarda en %APPDATA%/HekatanOpenSees/motor.json  {"ruta": "...OpenSees.exe o .dll"}.

    python hk_ops.py --motor      → imprime {"motor": "dll|openseespy|exe|", "ruta": "..."} (lo usa la ventana WPF)
"""
import json, os, shutil, sys

CONFIG = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "HekatanOpenSees", "motor.json")
EXE_TIPICOS = (r"C:\OpenSees3.7.1\OpenSees3.7.1\bin\OpenSees.exe", r"C:\OpenSees\bin\OpenSees.exe", r"C:\Program Files\OpenSees\bin\OpenSees.exe")


def _buscar(rel):
    """Sube por las carpetas hasta encontrar `rel` (hekatan-opensees/test/... o test/...); None si no está."""
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(8):
        for pre in ("", "hekatan-opensees"):
            p = os.path.join(d, pre, rel)
            if os.path.exists(p): return p
        d = os.path.dirname(d)
    return None


def ruta_configurada():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            r = (json.load(f).get("ruta") or "").strip()
        return r if r and os.path.exists(r) else None
    except (OSError, ValueError):
        return None


def detectar():
    """Devuelve (motor, ruta): ('dll', ruta_dll) | ('openseespy', carpeta) | ('exe', ruta_exe) | (None, None). No carga nada."""
    conf = ruta_configurada()
    # (a) DLL
    env = os.environ.get("HK_OPENSEES_DLL")
    if env is None:
        dll = _buscar(os.path.join("test", "OpenSees.dll"))
        if dll: return "dll", dll
    elif env.strip() and os.path.exists(env):
        return "dll", env
    if env is None and conf and conf.lower().endswith(".dll"):
        return "dll", conf
    # (b) openseespy instalado por el usuario
    try:
        if os.environ.get("HK_OPENSEES_PY") == "0": raise ImportError
        import importlib.util
        spec = importlib.util.find_spec("openseespy")
        if spec is not None:
            return "openseespy", os.path.dirname(spec.origin or "")
    except (ImportError, ValueError):
        pass
    # (c) OpenSees.exe  (HK_OPENSEES_EXE="" o "ninguno" desactiva esta opción)
    if os.environ.get("HK_OPENSEES_EXE") in ("", "ninguno"):
        return None, None
    for c in (os.environ.get("HK_OPENSEES_EXE"), conf if conf and conf.lower().endswith(".exe") else None,
              shutil.which("OpenSees"), shutil.which("OpenSees.exe"), *EXE_TIPICOS):
        if c and os.path.exists(c): return "exe", c
    return None, None


AVISO = ("OpenSees no está incluido en Hekatan OpenSees. Consíguelo de la fuente oficial: "
         "github.com/OpenSees/OpenSees o opensees.berkeley.edu (OpenSees.exe → indica su ruta en la app), "
         "o, si usas Python: pip install openseespy (la app lo detecta sola).")


def _num(x):
    try: return float(x)
    except ValueError: return x


# ---------------------------------------------------------------- (a) la DLL en un Tcl
def _iniciar_dll(dll):
    import tkinter
    # LAPACK/BLAS de 32 bits (LP64) de la compilación de Jorge: test/lp64mkl (oneMKL) o test/lp64 (OpenBLAS), solo si existen.
    mkl = _buscar(os.path.join("test", "lp64mkl", "liblapack.dll"))
    ob = _buscar(os.path.join("test", "lp64", "libopenblas.dll"))
    lapack = os.environ.get("HK_LAPACK_DIR") or (os.path.dirname(mkl) if mkl else (os.path.dirname(ob) if ob else ""))
    extra = [p for p in (lapack, os.path.dirname(dll), "C:/Program Files/GNU Octave/Octave-10.1.0/mingw64/bin") if p and os.path.isdir(p)]
    os.environ["PATH"] = ";".join(extra + [os.environ.get("PATH", "")])
    t = tkinter.Tcl()
    t.eval("load {%s}" % dll.replace("\\", "/"))

    def llamar(nombre, *args):
        args = [a.item() if hasattr(a, "item") else a for a in args]          # numpy → Python (repr de np.float64 no es un número para Tcl)
        r = t.eval(nombre + " " + " ".join(repr(a) if isinstance(a, float) else str(a) for a in args))
        partes = r.split()
        if not partes: return None
        return _num(partes[0]) if len(partes) == 1 else [_num(p) for p in partes]
    return t, llamar


# ---------------------------------------------------------------- (b) openseespy con un Tcl puente
_CON_CUERPO = {"pattern", "section", "fiberSection", "NDFiberSection"}   # la última palabra Tcl es un bloque { ... } de órdenes


def _iniciar_openseespy():
    import re, tkinter
    import openseespy.opensees as osp
    t = tkinter.Tcl()
    entero = re.compile(r"^[+-]?\d+$")

    def conv(s):
        if entero.match(s): return int(s)
        try: return float(s)
        except ValueError: return s

    def a_tcl(r):
        if r is None: return ""
        if isinstance(r, (list, tuple)): return " ".join(a_tcl(x) if not isinstance(x, (list, tuple)) else "{%s}" % a_tcl(x) for x in r)
        if isinstance(r, float): return repr(r)
        return str(r)

    def puente(nombre, f):
        def cmd(*args):
            args = list(args)
            cuerpo = None
            if nombre in _CON_CUERPO and args and ("\n" in args[-1] or ";" in args[-1] or re.match(r"^\s*[A-Za-z]", args[-1]) and " " in args[-1].strip()):
                cuerpo = args.pop()
            plano = []
            for a in args:                       # una lista Tcl ({1 2 3}, $valores) se aplana: openseespy recibe *valores
                partes = t.splitlist(a) if (" " in a or "\t" in a or "\n" in a) else (a,)
                plano.extend(conv(str(p)) for p in partes)
            try:
                r = f(*plano)
            except Exception as e:               # se vuelve error de Tcl (catch del guion / mensaje en el reporte)
                raise RuntimeError("%s: %s" % (nombre, e))
            if cuerpo is not None:
                t.eval(cuerpo)
            return a_tcl(r)
        return cmd

    for nombre in dir(osp):
        f = getattr(osp, nombre)
        if not nombre.startswith("_") and callable(f) and not isinstance(f, type):
            t.createcommand(nombre, puente(nombre, f))
    if hasattr(osp, "printModel"):
        t.createcommand("print", puente("print", osp.printModel))      # `print` del Tcl de OpenSees = printModel
    if hasattr(osp, "version"):
        t.createcommand("version", puente("version", osp.version))
    return t, osp


# ---------------------------------------------------------------- arranque (no al pedir solo --motor)
MOTOR, RUTA = detectar()
_T = None
_llamar = None
_osp = None
if __name__ != "__main__":
    if MOTOR == "dll":
        _T, _llamar = _iniciar_dll(RUTA)
        DLL = RUTA
    elif MOTOR == "openseespy":
        _T, _osp = _iniciar_openseespy()


def __getattr__(nombre):
    if nombre.startswith("__"): raise AttributeError(nombre)
    if _osp is not None: return getattr(_osp, nombre)
    if _llamar is not None: return lambda *a: _llamar(nombre, *a)
    if MOTOR == "exe":
        raise RuntimeError("Con OpenSees.exe (%s) solo se corren guiones .tcl completos; para llamadas desde Python instala openseespy." % RUTA)
    raise RuntimeError(AVISO)


def version():
    if _T is not None: return _T.eval("version")
    return MOTOR or ""


if __name__ == "__main__" and "--motor" in sys.argv:
    print(json.dumps({"motor": MOTOR or "", "ruta": RUTA or "", "config": CONFIG}, ensure_ascii=False))
