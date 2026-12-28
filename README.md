# fuzzython-fix: fallos encontrados

50 fallos de [yudivian/fuzzython](https://github.com/yudivian/fuzzython) (commit `9650204`), **ordenados de más a menos grave**. Todos se han reproducido ejecutando el código con Python 3.14.

La carpeta `fuzzython/` contiene el código de la librería, con su historial y su licencia, y ahí se hacen los arreglos. Los fallos ya arreglados llevan **Solucionado** en el título.

Cada fallo tiene su script de comprobación en `verificacion/`, con el mismo identificador. El comentario del principio del script explica el fallo con más detalle, y el script dice si ya está solucionado:

```bash
python3 verificacion/C5_trapezoid_desdifusion_falla_y_es_falsa.py   # un fallo
python3 verificacion/ejecutar_todos.py --rapido                      # resumen de todos
```

**Gravedad:** **C** crítico (no se puede usar, o da resultados falsos sin avisar) · **A** alto · **M** medio · **B** bajo.
Las rutas son relativas a `fuzzython/`, y los números de línea son los del commit `9650204`. `F1`–`F24` son los fallos ya documentados en el curso Penumbra; el resto son nuevos.

---

## Críticos

**C1 · No se puede instalar ni importar como paquete**
`setup.py:1,8,11` y los `import` de todos los archivos (p. ej. `adjective.py:1`, `ruleblock.py:1`, `norms/norms.py:1`)
Los módulos importan desde la raíz del repo (`from fsets.fuzzy_set import ...`). Por eso `from fuzzython.systems.mamdani import MamdaniSystem` falla, `pip install` mete en el entorno seis paquetes genéricos (`rules`, `store`, `systems`...) sin `fuzzython`, y un `utils.py` del usuario tapa el de la librería. `setup.py` usa `distutils`, retirado en Python 3.12.

**C2 · `time.clock` no existe: ningún sistema calcula** · F1
`utils.py:29,31`
`time.clock` se retiró en Python 3.8, y el decorador `timer` envuelve los tres `compute()`: todos lanzan `AttributeError`.

**C3 · Un FCL con errores se carga igual, a medias y sin avisar**
`store/reader.py:28-42`
El parser de ANTLR se salta lo que no entiende y devuelve un sistema distinto del escrito. Ejemplo: `_MAMDANI_` bien escrito da un sistema vacío. Si hay excepción, imprime y devuelve `None`.

**C4 · FCL Sugeno: `temp*0.6+2` pierde el `+2`, y `**` se lee como `*`**
`store/FCL.g:274-276,401,403`
El lexer lee `+2` como un número suelto (da 22.8 en vez de 24.8), `temp-1` falla, y del operador solo se guarda el primer carácter (`temp**2` da 76). `dump()` escribe estas reglas, así que guardar y releer cambia el resultado.

**C5 · `Trapezoid`: la desdifusión falla, y su atajo es falso** · F2 + nuevo
`fsets/trapezoid.py:50,56,62,68`
`sum(b[0]+c[0])` lanza `TypeError` en COG, COA, CM y MM. Y aunque se arregle, `(b + c)/2` solo vale para trapecios simétricos: en `(0,0) (1,1) (2,1) (5,0)` el COG real es 2.11, no 1.5.

**C6 · Dos bloques con la misma salida se contaminan**
`adjective.py:54-59,75-85` y `systems/mamdani.py:14-32`
La fuerza de cada regla se guarda dentro del `Adjective`, y se ejecutan todos los bloques antes de desdifusionar: un bloque solo da 33.67; acompañado, 20. Por lo mismo, la librería no es segura con hilos.

**C7 · Una entrada que falta reutiliza el valor de la llamada anterior**
`variable.py:37` y `ruleblock.py:82-91`
`compute({'temp': 33})` y luego `compute({})` dan lo mismo. Si falta en la primera llamada, lanza un `TypeError` que no dice qué variable falta.

**C8 · Cualquier error al desdifusionar se convierte en `default`** · F6 + nuevo
`variable.py:44-72`
Un `except Exception` con `print` hace que un fallo real y «ninguna regla disparó» den lo mismo. Y en ese segundo caso imprime el error interno `reduce() of empty iterable...`.

---

## Altos

**A1 · `SFunction` y `ZFunction` activadas no se recortan** · F5
`fsets/sfunction.py:68-82`
`minimize(0.5)` solo cambia los extremos, y en `ZFunction` devuelve una S. Mamdani con estas formas da resultados falsos.

**A2 · `Polygon` es inexacto con normas no lineales**
`fsets/polygon.py:155-170` (copias en `trapezoid.py:95-109` y `triangular.py:84-98`)
Aplica la norma solo en los vértices y une con rectas. Con `BDIF`, `EPROD`, `DPROD`, `BSUM`, `ASUM`, `ESUM`, `NSUM` o `PROD` entre polígonos, el error llega a 0.6. Solo es exacto con `MIN` y `MAX`.

**A3 · La unión de conjuntos separados rompe la desdifusión** · F17
`interval.py:110-133` y `fsets/fuzzy_set.py:172,222,242,260,355,393`
Dos intervalos que no se tocan dan un `Compound`, y `a, b = self.interval` falla: `Gaussian(0,1) ∪ Gaussian(10,1)` no tiene COG.

**A4 · `membership` enlazado a la clase equivocada** · F4
`fsets/fuzzy_set.py:56` y `fsets/sfunction.py:44`
`ZFunction.membership` da la S, y `Singleton` y `PiFunction` dan siempre 0. Las entradas difusas usan `membership`.

**A5 · `PiFunction` no se puede evaluar** · F3 + nuevo
`fsets/pifunction.py:33,35`
Pasa números donde se esperan puntos `(x, y)`. Además ignora `min_` y `max_` (`pifunction.py:26-27`).

**A6 · `ZFunction`: LM, RM, CM y MM devuelven el mínimo**
`fsets/sfunction.py:52-62`, que `zfunction.py` hereda
Devuelven siempre `c`, donde la S tiene su máximo; en la Z, ese punto es el mínimo.

**A7 · Sugeno: `eval` ejecuta código arbitrario** · F8
`rules/srule.py:15,28,31`
Una regla o un FCL puede ejecutar cualquier cosa en el equipo. Además, el consecuente solo ve las variables de su antecedente: `z = p*2` da `NameError`.

**A8 · FCL: `WITH 0.0` cuenta como peso 1**
`store/FCL.g:199`
`w or 1` convierte 0.0 en 1.

**A9 · FCL: los nombres de variable y término colisionan**
`store/FCL.g:231,269,270,283,315`
Se concatenan sin separador: la variable `ab` con término `c` y la variable `a` con término `bc` dan la misma clave.

**A10 · `fuzzify_with` entra en bucle infinito**
`fsets/fuzzy_set.py:137-144`
Si los intervalos solo comparten un punto, el paso es 0 y el `while` no termina.

**A11 · Las entradas difusas ignoran la prolongación de `Polygon`**
`fsets/fuzzy_set.py:134-136` y `fsets/polygon.py:70-72`
Con `cold = Polygon((0,1),(15,1),(20,0))`, la entrada nítida -10 da grado 1 y la entrada difusa «unos -10» da 0.

**A12 · Normas inválidas aceptadas en silencio** · F12 + nuevo
`norms/norms.py:90-109` y `ruleblock.py:24-37`
Un nombre que no existe devuelve `None` con un `print`. No se comprueba el tipo: `activation='MAX'` se acepta, y `AND` igual a `ZADEH` falla al calcular. `get_norm('max1')` devuelve `None` sin avisar.

**A13 · `COA` entra en bucle infinito** · Solucionado
`fsets/fuzzy_set.py:164-190,368-384`
Un Mamdani con salida `Gaussian(10,2)` y `COA` se colgaba cuando la regla disparaba con 0.65, 0.7 o 0.8. `area_` sumaba a veces un paso de más, `COA` no llegaba a la precisión pedida, y el paso acababa siendo tan pequeño que `a += step` no avanzaba. Ahora `area_` cuenta los pasos y `COA` para cuando ya no puede acercarse más.

---

## Medios

**M1 · Se acepta un adjetivo de otra variable**
`rules/parser.py:106-111` y `operators/parser.py:117-127`
`if temp is short ...` (con `short` de la salida) calcula sin error.

**M2 · El analizador ignora el texto sobrante y valida con `assert`**
`operators/parser.py:37-39,66,71,74,105`, `rules/parser.py:20,94`, `systems/system.py:30`
`if temp is hot xor temp is cold then ...` se acepta como `if temp is hot`. Con `python -O`, los `assert` desaparecen.

**M3 · «is» y «with» se buscan dentro de los nombres** · F9 + nuevo
`rules/parser.py:35,39-41`
En Sugeno, `z = dist*2` se toma por Mamdani y `z = within*2` se parte por «with».

**M4 · `ACCU` no actúa entre reglas con el mismo adjetivo** · F7
`adjective.py:54-59`
La fuerza se combina siempre con máximo, así que `BSUM` da lo mismo que `MAX`.

**M5 · Sugeno y Tsukamoto devuelven 0 cuando nada dispara**
`systems/sugeno.py:21-24`, `systems/tsukamoto.py:20-27`, `rules/trule.py:69-70,81-82`
Un 0 real y «ninguna regla disparó» no se distinguen. En Tsukamoto, una regla más fuerte que su consecuente se descarta sin avisar.

**M6 · Tsukamoto acepta consecuentes no monótonos** · F22
`rules/trule.py:60-92`
La bisección da cualquier cosa, sin error.

**M7 · `Polygon` no trata su prolongación igual en todas partes** · F18 + nuevo
`fsets/polygon.py:35-38,155-160,227-243`
`__call__` prolonga los extremos, pero `area_` solo cuenta la prolongación izquierda: `Polygon((0,1),(1,1)).area_(-1, 2)` da 2, que no es ni 3 ni 1. Hay que decidir una sola semántica.

**M8 · `complement` y `coordinates` fallan en las subclases** · F10
`fsets/fuzzy_set.py:108,395`
Usan `self.function`, que es `None`: `~Gaussian(0,1)` falla.

**M9 · `Polynomial` no se construye con tupla ni se imprime** · F14
`fsets/polynomial.py:18,189`
Falta importar `Interval`, y `join` recibe números. `grade` cuenta coeficientes, no el grado (`polynomial.py:143-147`).

**M10 · `Gaussian` solo cubre ±1 desviación**
`fsets/gaussian.py:18`
Su área sale 1.71 en vez de 2.51: se pierde el 32 %. `repr` muestra el intervalo en vez de la altura (`gaussian.py:53-54`).

**M11 · La librería imprime en pantalla**
`utils.py:35-36` (en cada `compute`), `ruleblock.py:91`, `variable.py:71`, `norms/norms.py:108`, `norms/max1.py:10`, `store/reader.py:39-40`
Debería usar `logging` o `warnings`. Además, `timer` no usa `functools.wraps`.

**M12 · Salidas `Singleton`: COG da el default y COGS ignora la altura**
`fsets/singleton.py:62-63` y `variable.py:49-62`
Un singleton activado tiene área 0 y COG divide por 0. COGS no usa la `y` del singleton y salta sin avisar los adjetivos que no son singletons.

**M13 · `Polygon.MM` promedia solo los vértices** · F20
`fsets/polygon.py:102-111`
En `sample.py` da 32.67; la media real de la meseta es 34.

**M14 · El paso acumulado con `+=` produce error numérico** · F19
`fsets/fuzzy_set.py:142-144,225-232,245-250,263-268,359-365,378-383,396-398` y `fsets/polygon.py:299-302`
El área de la función 1 en [0, 1] da 1.14 con resolución 7. LM, RM y MM casi nunca evalúan el extremo derecho. La parte de `area_` (378-383) ya está arreglada con A13.

**M15 · No se pueden hacer bordes verticales** · F21 + nuevo
`fsets/polygon.py:357`, `trapezoid.py:23-25`, `triangular.py:24-25`, `polygon.py:258-261`
`Trapezoid((0,0),(0,1),...)` divide por 0, y `Polygon` fusiona los puntos con la misma `x`: no se puede dibujar un escalón.

**M16 · `maximize` con un número cambia la forma**
`fsets/polygon.py:161-163`
No añade los cruces: `maximize(0.5)` de un triángulo vale 0.6 donde debería valer 0.5.

**M17 · `Polygon.complement` ignora su argumento** · F11
`fsets/polygon.py:59`
Usa `self.cnorm` en vez de la norma que se le pasa, y pierde las normas del original.

**M18 · Sugeno en Python: sin `-x`, `**` ni `//`**
`variable.py:80-111`
`Variable` no define `__neg__`, `__pow__` ni `__floordiv__`. `__div__` es de Python 2.

**M19 · FCL: otros fallos de la gramática** · F23 + nuevo
En `store/FCL.g`:
- `:87` la errata `_MAMDAMI_`; `_MAMDANI_` no se reconoce.
- `:158` `ACT` es opcional y no tiene valor por defecto: todo da el default.
- `:287` `WITH nombre` usa `scope`, que no existe.
- `:305` `RANGE` se lee y se descarta.
- `:386-389,406-410` los números con exponente o sin parte entera (`1e-1`, `.5`) no se aceptan.
- `:328` `TERM x := nombre` falla.
- `:266-267` Tsukamoto descarta las conclusiones que siguen a la primera.
- `:149-151` el orden de los bloques es más rígido que en la norma.

**M20 · `dump()` no siempre se puede volver a leer**
`systems/system.py:91-118`, `variable.py:119-131`, `ruleblock.py:96-105`
Se pierden `OR` y `NOT`, la altura de los `Singleton` (`singleton.py:73-74`) y `temp*0.6+2` (C4). Los números con exponente no se pueden releer. `Gaussian`, `Gamma` y `default=None` solo se releen gracias a C3. Una norma propia hace fallar a `dump`, un `FuzzySet` genérico se escribe como «Fuzzy Set», y las reglas se numeran con un contador global.

**M21 · La dependencia `antlr3` no está declarada ni en PyPI**
`store/reader.py:8,12-14` y `sample.py:1`
El runtime de antlr3 para Python 3 solo está en GitHub, y `sample.py` falla sin él. El comentario de `reader.py:12-14` está desfasado: no hace falta ningún parche.

**M22 · Un `with` en medio del consecuente cambia el peso de toda la regla** · Solucionado
`rules/parser.py:68-81`
En `tm is short with 0.2 , tm is large with 0.9`, las dos conclusiones se calculaban con 0.9. El peso es de la regla entera, como en FCL, así que ahora un `with` que no está al final lanza un error. Para dar un peso distinto a cada conclusión se escriben dos reglas.

---

## Bajos

**B1 · `outputs=` y bloques con el mismo nombre**
`systems/mamdani.py:28` y `systems/system.py:31`
`outputs=` se aplica a todos los bloques, un bloque con el mismo nombre pisa al anterior, y Sugeno y Tsukamoto ignoran `outputs`.

**B2 · `Variable(nombre, adjetivo)` toma el adjetivo como unidad**
`variable.py:12`
`unit` es posicional, así que el primer adjetivo se pierde.

**B3 · Detalles del analizador de reglas**
`rules/parser.py:24-37,72-79`, `operators/parser.py:31,68`, `rules/rule.py:11,25-26`
Las palabras clave solo se admiten en minúsculas (salvo `NOT (`, solo en mayúsculas), y ` then ` necesita un espacio exacto. Los prefijos desconocidos se ignoran. Los mensajes de error son crípticos (`substring not found`, `IndexError`). `scope=None` usa los globales del analizador, y las reglas se numeran con un contador global.

**B4 · `Interval` y `Compound`** · F15, F16 + nuevo
En `interval.py`:
- `:47` `middle` devuelve la mitad del ancho, no el punto medio.
- `:164` `Interval(2,4) == (2,4)` da `False`.
- `:160-166` no tiene `__hash__`, así que no se puede meter en un `set`.
- `:158` hace `return TypeError` en vez de `raise`.
- `:139-143` `* 2` devuelve `None`.
- `:81-82` `bool(Interval(3,3))` da `False`.
- `:237-261` no fusiona los tramos que se solapan.
- `:72-73` `sampling` de un intervalo infinito devuelve solo los extremos.

**B5 · API de `Polygon` y `FuzzySet`** · F13 + nuevo
- `rules/rule.py:50` la errata `p.adective`.
- `fsets/polygon.py:311-324` `p[i] = v` es ambiguo.
- `polygon.py:201-202` `merge_points` con un polígono vacío falla.
- `fsets/gamma.py:22-23` no acepta una tupla como intervalo.
- `fsets/fuzzy_set.py:85-87,97-99` `&` y `|` con un número fallan.
- `fuzzy_set.py:409-410` iterar un conjunto da sus normas.
- `fuzzy_set.py:162`, `polygon.py:99` COG divide por un área 0.

**B6 · `SyntaxWarning` en los docstrings** · F24
`fsets/gamma.py:10`, `pifunction.py:14`, `trapezoid.py:14`, `triangular.py:13,70`, `zfunction.py:12`
Los dibujos ASCII contienen `\_` o `\ `. Basta con usar `r"""..."""`.

**B7 · Código muerto, erratas y estilo**
- `README.md:6` dice «Mandani».
- No se usan `_COA` (`fuzzy_set.py:192-204`), `get_x` (`trule.py:20-58`), `crisp` (`srule.py:30-31`), `_lines` ni el `raise` de `polygon.py:44`.
- `__repr__` aparece dos veces en `operators/parser.py:130-137`.
- `variable.py:135` oculta el valor 0.
- `operators/binary.py:48,52` sangra mal la salida de `print_tree`.
- `Triangular.built_from` no sigue el nombre `build_from` de `Rect`.
