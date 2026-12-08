# Aviso sobre OpenSees / OpenSees notice

**ES.** Hekatan OpenSees es una **interfaz propia** (código de Hekatan: editor WPF, reporte `oscalc.py`, `corroborar.py`,
`hk_ops.py`, visores JS y ejemplos `.tcl`). **Usa OpenSees como motor de cálculo, pero OpenSees no está incluido**:
ni este repositorio ni el instalador contienen OpenSees (ni `OpenSees.exe`, ni `OpenSees.dll`, ni sus librerías).
Cada usuario lo obtiene de la fuente oficial y acepta su licencia:

- <https://github.com/OpenSees/OpenSees> (releases) u <https://opensees.berkeley.edu> → `OpenSees.exe` (en la app: «Indicar ruta…»);
- o, si usa Python, `pip install openseespy`.

`hk_ops.py` detecta el motor que el usuario tenga (una `OpenSees.dll` propia, `openseespy` u `OpenSees.exe`) y la app
lo usa tal cual; si no hay ninguno, muestra un aviso con esas fuentes y no instala nada por su cuenta.

OpenSees es Copyright © 1999-2020 The Regents of the University of California, con su propia licencia
(<https://github.com/OpenSees/OpenSees/blob/master/COPYRIGHT>). La licencia MIT de este repositorio cubre **solo el código
propio de Hekatan**, no OpenSees.

**EN.** Hekatan OpenSees is an **original GUI** (Hekatan's own code). It **uses OpenSees as its solver, but OpenSees is not
included**: neither this repository nor the installer contains OpenSees (no `OpenSees.exe`, `OpenSees.dll` or its libraries).
Each user gets it from the official source (github.com/OpenSees/OpenSees, opensees.berkeley.edu, or `pip install openseespy`)
and accepts its license. `hk_ops.py` detects whatever solver the user has; if none is found the app shows a notice with
those sources and installs nothing by itself. OpenSees is Copyright © The Regents of the University of California.
This repository's MIT license covers only Hekatan's own code.
