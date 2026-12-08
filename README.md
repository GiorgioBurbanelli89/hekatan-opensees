# Hekatan OpenSees (WPF)

Editor de scripts **OpenSees (Tcl)** con el reporte al lado, para Windows (.NET 10, WPF + WebView2).
Escribes o eliges un ejemplo, el **AutoRun** calcula solo y el reporte muestra el modelo, la deformada con color,
las tablas de desplazamientos y los valores exportados con `puts "HEKATAN:nombre=valor"`.

- Menús que insertan comandos de OpenSees (Modelo, Materiales, Elementos, Cargas, Análisis, Gráficas, Resultados).
- **Ejemplos**: voladizo, pórticos, muro, galpón, taludes y un submenú **Cimentaciones y suelo-estructura**
  (funciones de impedancia NIST GCR 12-917-21, zapata rígida sobre Winkler).
- **Corroborar**: corre el mismo script en el `OpenSees.exe` oficial y compara los valores.
- Exportar el reporte a HTML o PNG; tema oscuro y claro; canal de pruebas `--ctl` (ver `MainWindow.Ctl.cs`).

## OpenSees no está incluido

Hekatan OpenSees **usa OpenSees como motor de cálculo, pero no lo incluye** (ni en este repositorio ni en el instalador).
Cada usuario lo consigue de la fuente oficial y acepta su licencia. Ver [NOTICE_OPENSEES.md](NOTICE_OPENSEES.md).

## Instalación

1. **Instala Hekatan OpenSees** (o compílalo, ver abajo). Necesita .NET 10 Desktop Runtime y Python 3 (con tkinter y Pillow).
2. **Instala el motor OpenSees desde la fuente oficial**, una de las dos:
   - descarga OpenSees desde <https://github.com/OpenSees/OpenSees> (releases) u <https://opensees.berkeley.edu>
     y, en la app, pulsa **Indicar ruta…** y elige tu `OpenSees.exe`;
   - o, si usas Python: `pip install openseespy` (la app lo detecta sola).
3. Listo. Si la app no encuentra ningún motor, muestra un aviso con esas dos opciones (no instala nada por su cuenta).

Orden en que se busca el motor (`hk_ops.py`): una `OpenSees.dll` propia (`HK_OPENSEES_DLL`), luego `openseespy`,
luego `OpenSees.exe` (`HK_OPENSEES_EXE`, la ruta guardada en `%APPDATA%\HekatanOpenSees\motor.json` o el `PATH`).

## Compilar

```
dotnet build HekatanOpenSees.csproj -c Release
```

## Créditos

OpenSees (UC Berkeley, PEER) y sus desarrolladores, entre ellos Massimo Petracca y Guido Camata (elementos y materiales ASD).

## Terceros incluidos

Plotly.js (MIT), vtk.js (BSD-3-Clause); AvalonEdit (MIT) y WebView2 vía NuGet.

## Licencia

MIT, © 2026 Hekatan Engineers (Giorgio Burbanelli), solo para el código propio de Hekatan. Ver `LICENSE` y
[NOTICE_OPENSEES.md](NOTICE_OPENSEES.md). OpenSees © The Regents of the University of California, con su propia licencia.
