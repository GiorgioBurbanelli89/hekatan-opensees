# -*- coding: utf-8 -*-
"""Corrobora un script OpenSees: lo corre con el motor de Hekatan OpenSees (el que detecta hk_ops: DLL, openseespy u
OpenSees.exe) y con el OpenSees oficial, y compara los valores que el script exporta con `puts "HEKATAN:nombre=valor"`.

    python corroborar.py modelo.tcl

OpenSees no viene incluido. El juez es OTRO programa: HK_OPENSEES_EXE, la ruta de OpenSees.exe configurada en la app
(%APPDATA%/HekatanOpenSees/motor.json), el PATH o la carpeta típica C:/OpenSees3.7.1; si no hay OpenSees.exe y el motor
es la DLL, el juez es openseespy (si el usuario lo instaló)."""
import os, re, shutil, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import hk_ops


def exportados(texto):
    d = {}
    for ln in texto.splitlines():
        m = re.match(r"\s*(?:HEKATAN|CALCPAD):\s*([^=\s]+)\s*=\s*(\S+)", ln)
        if m:
            try: d[m.group(1)] = float(m.group(2))
            except ValueError: pass
    return d


def con_hekatan(src):
    import oscalc
    out, err, _ = oscalc.run_opensees(src)
    return exportados(out), err


def buscar_exe():
    conf = hk_ops.ruta_configurada()
    for c in (os.environ.get("HK_OPENSEES_EXE"), conf if conf and conf.lower().endswith(".exe") else None,
              shutil.which("OpenSees"), shutil.which("OpenSees.exe"), *hk_ops.EXE_TIPICOS):
        if c and os.path.exists(c): return c
    return None


def con_oficial(exe, tcl):
    # en el OpenSees oficial `puts` imprime a stderr/stdout; se corre en una carpeta aparte para no ensuciar la del modelo
    with tempfile.TemporaryDirectory() as d:
        p = subprocess.run([exe, tcl], cwd=d, capture_output=True, text=True, timeout=300, errors="replace", stdin=subprocess.DEVNULL)
    salida = p.stdout + chr(10) + p.stderr
    malas = [l.strip() for l in salida.splitlines() if re.search(r"invalid command name|can.t read|wrong # args|ERROR|syntax error", l, re.I)]
    return exportados(salida), ("; ".join(malas[:3]) if malas else "")


def con_openseespy(tcl):
    """Juez alternativo: el mismo guion en openseespy, en otro proceso y sin la DLL."""
    env = dict(os.environ, HK_OPENSEES_DLL="", HK_OPENSEES_EXE="", PYTHONIOENCODING="utf-8")
    cod = ("import sys; sys.path.insert(0, %r); import hk_ops, oscalc; assert hk_ops.MOTOR == 'openseespy'; "
           "o, e, _ = oscalc.run_opensees(open(%r, encoding='utf-8').read()); print(o); print('HKERR:' + (e or ''))") % (AQUI, tcl)
    p = subprocess.run([sys.executable, "-c", cod], capture_output=True, text=True, timeout=600, errors="replace", env=env,
                       stdin=subprocess.DEVNULL)
    malas = [l[6:] for l in p.stdout.splitlines() if l.startswith("HKERR:") and l[6:].strip()]
    if p.returncode and not malas: malas = [p.stderr.strip()[-300:]]
    return exportados(p.stdout), "; ".join(malas)


def main():
    tcl = os.path.abspath(sys.argv[1])
    if hk_ops.MOTOR is None:
        print(hk_ops.AVISO); return 2
    src = open(tcl, encoding="utf-8").read()
    a, err_a = con_hekatan(src)
    print("Hekatan OpenSees (motor: %s):" % hk_ops.MOTOR, ", ".join(f"{k}={v:.8g}" for k, v in a.items()) or "(sin valores exportados)")
    if err_a: print("  aviso:", err_a[:300])
    exe = buscar_exe()
    if exe:
        b, err_b = con_oficial(exe, tcl)
        juez = "OpenSees oficial (%s)" % exe
    else:
        import importlib.util
        if hk_ops.MOTOR != "dll" or importlib.util.find_spec("openseespy") is None:
            print("No encuentro el OpenSees oficial (OpenSees.exe) para comparar. Descárgalo de github.com/OpenSees/OpenSees "
                  "u opensees.berkeley.edu e indica su ruta en la app (o define HK_OPENSEES_EXE)."); return 2
        b, err_b = con_openseespy(tcl)
        juez = "openseespy"
    print(juez + ":", ", ".join(f"{k}={v:.8g}" for k, v in b.items()) or "(sin valores exportados)")
    if err_b: print("  ERROR en el juez:", err_b[:300])
    if not a or not b:
        print("Falta exportar valores: agrega al script  puts \"HEKATAN:nombre=[valor]\""); return 3
    print("\n%-16s %16s %16s %12s" % ("valor", "Hekatan", "juez", "dif. %"))
    peor = 0.0
    for k in a:
        if k in b:
            dif = abs(a[k] - b[k]) / max(abs(b[k]), 1e-6) * 100
            peor = max(peor, dif)
            print("%-16s %16.8g %16.8g %12.2e" % (k, a[k], b[k], dif))
    print("\nResultado:", "CORROBORADO (dif. máx %.2e %%)" % peor if peor < 1e-4 else "DIFERENCIA %.3e %% — revisar" % peor)
    return 0 if peor < 1e-4 else 1


if __name__ == "__main__":
    sys.exit(main())
