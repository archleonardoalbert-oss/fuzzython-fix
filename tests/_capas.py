"""Lo que comparten los tests de esta carpeta. No es un test: no hay que ejecutarlo.

Cada test (C1.py, C2.py, ...) comprueba un fallo por capas, de lo más pequeño a lo más grande, y se
detiene en la primera que falla: ahí está el problema, y lo que viene detrás depende de ella. Se
ejecutan sin argumentos y desde cualquier carpeta:

    python3 tests/C1.py

Los valores correctos no salen de fuzzython: son números calculados a mano o integrales hechas aquí.
"""
import sys
sys.dont_write_bytecode = True

import ast
import contextlib
import io
import os
import random
import re
import signal
import subprocess
import textwrap
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'verificacion'))
from _comun import *                                                      # noqa: E402,F403
from _comun import BASE, MODO, REPO, RUTAS, VENDOR, Falla, _alarma, _Colgado   # noqa: E402

# La carpeta con el código, esté como esté organizado el repo
LIB = next((d for d in (REPO / 'src' / 'fuzzython', REPO / 'fuzzython', REPO) if (d / 'systems').is_dir()), REPO)

Colgado = _Colgado
PAGINA = {'C1': (1, 2), 'C2': (1, 4), 'C3': (1, 5), 'C4': (1, 6), 'C5': (1, 8), 'C6': (1, 9), 'C7': (1, 11),
          'C8': (1, 12), 'A1': (1, 13), 'A2': (2, 2), 'A3': (2, 4), 'A4': (2, 6), 'A5': (2, 7), 'A6': (2, 9),
          'A7': (2, 10), 'A8': (2, 12), 'A9': (2, 13), 'A10': (2, 15)}
ANCHO = 88
COLOR = sys.stdout.isatty() and not os.environ.get('NO_COLOR')


def pinta(codigo, texto):
    return f'\033[{codigo}m{texto}\033[0m' if COLOR else texto


verde, rojo, gris, negrita = (lambda t, c=c: pinta(c, t) for c in ('1;32', '1;31', '2', '1'))

# Causas que pueden aparecer en cualquier test. Las de cada test se miran antes que estas.
GENERALES = [
    ("has no attribute 'clock'", 'Todavía se usa time.clock, que ya no existe. Es el fallo C2.'),
    ('attempted relative import', 'Un import con más puntos de los que tocan, o el paquete a medio convertir (C1). '
     'Un punto es la carpeta del propio archivo; dos, la de arriba.'),
    ('no module named', 'Un import que no encuentra su módulo. Si estás con C1, este archivo o el que lo usa está '
     'a medio convertir.'),
    ('cannot import name', 'Un import pide un nombre que ese archivo ya no tiene: se ha borrado, renombrado, o los '
     'dos archivos se importan el uno al otro.'),
    ("'interval' and 'interval'", 'Un cálculo ha recibido dos tramos en lugar de dos números. Es el fallo A3: '
     'conjuntos separados.'),
    ('no __dict__ for setting', 'La clase usa __slots__ y se guarda un atributo que no está en esa lista. Falta '
     'añadir su nombre.'),
    ('positional argument', 'Una función recibe más o menos datos de los que espera: han cambiado sus argumentos y '
     'falta actualizar un sitio que la llama, o al revés.'),
    ('unexpected keyword argument', 'Se llama a una función con un argumento que ya no tiene ese nombre.'),
    (RecursionError, 'Un método se llama a sí mismo sin parar.'),
    (NameError, 'Se usa un nombre que no existe en ese archivo: está mal escrito o falta importarlo.'),
    (_Colgado, 'El cálculo no termina: hay un bucle infinito.'),
]


# ------------------------------------------------------------------------------ dónde está cada cosa

def relativo(ruta):
    try:
        return 'fuzzython/' + str(Path(ruta).resolve().relative_to(REPO))
    except ValueError:
        return str(ruta)


def leer(archivo):
    return (LIB / archivo).read_text(encoding='utf-8', errors='replace')


def lugar(archivo, trozo=None):
    """'fuzzython/variable.py:49   try:' con la línea de hoy, aunque el código se haya movido."""
    ruta = LIB / archivo if (LIB / archivo).exists() else REPO / archivo
    if not ruta.is_file():
        return relativo(ruta)
    for i, linea in enumerate(ruta.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if trozo and trozo in linea:
            return f'{relativo(ruta)}:{i}   {linea.strip()[:60]}'
    return relativo(ruta)


def donde_salto(error):
    """La última línea de fuzzython por la que pasó el error."""
    if isinstance(error, SyntaxError) and error.filename:
        return f'{relativo(error.filename)}:{error.lineno}   {(error.text or "").strip()[:60]}'
    pasos = [f for f in reversed(traceback.extract_tb(error.__traceback__))
             if Path(f.filename).is_absolute() and Path(f.filename).resolve().is_relative_to(REPO)]
    if isinstance(error, _Colgado):                  # interesa el bucle, no la función que se estaba llamando dentro
        pasos = [f for f in pasos if tiene_bucle(f)] or pasos
    if pasos:
        return f'{relativo(pasos[0].filename)}:{pasos[0].lineno}   {(pasos[0].line or "").strip()[:60]}'


def tiene_bucle(paso):
    for n in ast.walk(ast.parse(Path(paso.filename).read_bytes())):
        if isinstance(n, ast.While) and n.lineno <= paso.lineno <= n.end_lineno:
            return True
    return False


def archivos_python():
    return sorted(p for p in REPO.rglob('*.py')
                  if not {'.git', 'build', '.venv', 'venv'} & set(p.relative_to(REPO).parts))


# ------------------------------------------------------------------------------ capas

class Capa:
    """Las comprobaciones de una capa. Cada método prueba una cosa y apunta el resultado."""

    def __init__(self, titulo, significa, mirar, falta):
        self.titulo, self.significa, self.mirar, self.falta = titulo, significa, mirar, falta
        self.hechas, self.fallos, self.colgada = 0, [], False

    def _ejecutar(self, f, t):
        """Devuelve (resultado, error). Nada de lo que imprima la librería llega a la pantalla."""
        signal.signal(signal.SIGALRM, _alarma)
        signal.alarm(t)
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return f(), None
        except (_Colgado, Exception) as e:
            return None, e
        finally:
            signal.alarm(0)

    def _apuntar(self, que, debia, salio, resultado=None, error=None, pistas=()):
        self.colgada = self.colgada or isinstance(error, _Colgado)
        self.fallos.append(dict(que=que, debia=debia, salio=salio, salto=error and donde_salto(error),
                                colgado=isinstance(error, _Colgado),
                                pista=self._pista(resultado, error, pistas)))
        return False

    @staticmethod
    def _pista(resultado, error, pistas):
        texto = f'{type(error).__name__}: {error}'.lower() if error is not None else ''
        for cond, explicacion in [*pistas, *GENERALES]:
            if isinstance(cond, str):
                ok = cond.lower() in texto
            elif isinstance(cond, type):
                ok = isinstance(error, cond) or (error is None and isinstance(resultado, cond))
            elif callable(cond):
                try:
                    ok = error is None and bool(cond(resultado))
                except Exception:
                    ok = False
            else:
                ok = isinstance(resultado, (int, float)) and abs(resultado - cond) <= 0.02
            if ok:
                return explicacion

    @staticmethod
    def _contar(error, t):
        if isinstance(error, _Colgado):
            return f'no termina (cortado a los {t} segundos)'
        if isinstance(error, Falla):
            return str(error)
        return f'{type(error).__name__}: {str(error)[:260]}'

    def da(self, que, f, esperado, tol=1e-6, pistas=(), t=10):
        """f() tiene que dar el número `esperado`."""
        if self.colgada:
            return False
        self.hechas += 1
        r, e = self._ejecutar(lambda: numero(f()), t)
        debia = f'{esperado:.6g}'
        if e is not None:
            return self._apuntar(que, debia, self._contar(e, t), error=e, pistas=pistas)
        try:
            ok = abs(float(r) - esperado) <= tol and not isinstance(r, bool)
        except (TypeError, ValueError):
            ok = False
        salio = f'{r:.6g}' if isinstance(r, (int, float)) else repr(r)[:200]
        return ok or self._apuntar(que, debia, salio, resultado=r, pistas=pistas)

    def rechaza(self, que, f, nombra=(), pistas=(), t=10):
        """f() tiene que lanzar un error, y su mensaje citar alguno de los textos de `nombra`."""
        if self.colgada:
            return False
        self.hechas += 1
        nombra = [nombra] if isinstance(nombra, str) else list(nombra)
        debia = 'un error' + (f' que nombre {" o ".join(f"«{n}»" for n in nombra)}' if nombra else '')
        r, e = self._ejecutar(f, t)
        if isinstance(e, _Colgado):
            return self._apuntar(que, debia, self._contar(e, t), error=e, pistas=pistas)
        if e is None:
            return self._apuntar(que, debia, f'ningún error; devuelve {str(r)[:120]}', resultado=r, pistas=pistas)
        if nombra and not any(n.lower() in str(e).lower() for n in nombra):
            return self._apuntar(que, debia, self._contar(e, t), error=e, pistas=pistas)
        return True

    def cumple(self, que, f, debia, pistas=(), t=10):
        """f() devuelve None si todo va bien, o un texto que cuenta lo que ha salido."""
        if self.colgada:
            return False
        self.hechas += 1
        r, e = self._ejecutar(f, t)
        if e is not None:
            return self._apuntar(que, debia, self._contar(e, t), error=e, pistas=pistas)
        return r is None or self._apuntar(que, debia, str(r), resultado=r, pistas=pistas)

    def curva(self, que, conjunto, referencia, xs, tol=1e-9, pistas=(), t=10):
        """El conjunto que devuelve conjunto() vale lo mismo que `referencia` en todos los puntos `xs`."""
        if self.colgada:
            return False
        self.hechas += 1

        def peor():
            c = conjunto()
            return max(((abs(c(x) - referencia(x)), x, c(x)) for x in xs), key=lambda p: p[0])
        r, e = self._ejecutar(peor, t)
        if e is not None:
            return self._apuntar(que, 'una curva que se pueda evaluar', self._contar(e, t), error=e, pistas=pistas)
        dif, x, valor = r
        return dif <= tol or self._apuntar(que, f'{referencia(x):.4g} en x = {x:.4g}', f'{valor:.4g}',
                                           resultado=valor, pistas=pistas)


class Problema:
    def __init__(self, ident, titulo, clases=()):
        self.ident, self.titulo, self.capas = ident, titulo, []
        self.clases = clases
        self.capa('La librería se puede importar', 'La librería no carga, así que no se puede probar nada más.')(
            self._importar)

    def capa(self, titulo, significa, mirar=(), falta=None):
        """`falta`: el otro fallo que hay que arreglar antes si esta capa no pasa."""
        def deco(f):
            self.capas.append((Capa(titulo, significa, mirar, falta), f))
            return f
        return deco

    def _importar(self, c):
        def compila(p):
            compile(p.read_bytes(), str(p), 'exec', dont_inherit=True)
        mal = 'Hay un error de escritura en ese archivo: Python no puede ni leerlo. No tiene que ver con ' \
              f'{self.ident} en sí; suele ser un paréntesis, dos puntos o la sangría.'
        for p in archivos_python():
            if not c.cumple(f'leer {relativo(p)}', lambda p=p: compila(p), 'que Python entienda el archivo',
                            pistas=[(SyntaxError, mal), (ValueError, mal)]):
                return
        for n in self.clases or ('MamdaniSystem', 'SugenoSystem', 'TsukamotoSystem', 'Polygon', 'Variable'):
            c.cumple(f'importar {n}', lambda n=n: self._traer(n), 'que se importe')

    @staticmethod
    def _traer(nombre):
        try:
            fz(nombre)
        except Exception as e:
            real = error_como_paquete() if MODO == 'raiz' else None
            if real:
                raise Falla(real)
            raise e

    def ejecutar(self, regresion=True):
        if regresion:
            self.capa('Lo que ya funcionaba sigue igual',
                      f'{self.ident} parece arreglado, pero algo que antes daba bien ha dejado de hacerlo. Mira qué '
                      'más usa el código que has cambiado.')(sigue_igual)
        print(f'\n{negrita(self.ident)} · {self.titulo}\n')
        n = len(self.capas)
        for i, (capa, f) in enumerate(self.capas, 1):
            cabeza = f'  capa {i}  {capa.titulo} '
            print(cabeza + gris('.' * max(3, 70 - len(cabeza))), end=' ', flush=True)
            f(capa)
            if capa.fallos:
                print(rojo('FALLA') + f'  ({len(capa.fallos)} de {capa.hechas})')
                for j, (otra, _) in enumerate(self.capas[i:], i + 1):
                    print(gris(f'  capa {j}  {otra.titulo} (sin mirar)'))
                self._explicar(capa, i, n)
                sys.exit(1)
            print(verde('bien'))
        total = sum(c.hechas for c, _ in self.capas)
        print(f'\n{verde(self.ident + " SOLUCIONADO")}: pasan las {total} comprobaciones de las {n} capas.\n')
        sys.exit(0)

    def _explicar(self, capa, i, n):
        if capa.falta:
            print(f'\n{rojo(f"{self.ident} TODAVÍA NO ESTÁ")}: se para en la capa {i} de {n}, '
                  f'porque antes hay que terminar {capa.falta}.\n')
        else:
            print(f'\n{rojo(f"{self.ident} TODAVÍA NO ESTÁ SOLUCIONADO")}: se para en la capa {i} de {n}.\n')
        x = capa.fallos[0]
        campo('Se probó', x['que'])
        campo('Debería dar', x['debia'])
        campo('Ha dado', x['salio'])
        print()
        campo('Qué pasa', x['pista'] or capa.significa)
        print()
        sitios = [lugar(*(m if isinstance(m, tuple) else (m,))) for m in capa.mirar]
        if x['salto']:
            sitios = [x['salto'] + ('   <- aquí se queda' if x['colgado'] else '   <- aquí salta el error')] + [s for s in sitios if s != x['salto']]
        g, pag = PAGINA[capa.falta if capa.falta in PAGINA else self.ident]
        for j, s in enumerate(sitios + [f'guía {g}, página {pag}']):
            print(f'  {"Dónde mirar" if j == 0 else "":<14}{s}')
        otros = [f['que'] for f in capa.fallos[1:]]
        if otros:
            print()
            campo('También falla', '; '.join(otros[:4]) + (f'; y {len(otros) - 4} más' if len(otros) > 4 else ''))
        print()


def campo(nombre, texto):
    lineas = textwrap.wrap(str(texto), ANCHO - 16) or ['']
    print(f'  {nombre:<14}' + ('\n' + ' ' * 16).join(lineas))


def error_como_paquete():
    """Si C1 está a medias, el error útil es el que sale al importar `fuzzython` como paquete."""
    if not any(re.search(r'^\s*from \.', p.read_text(errors='replace'), re.M)
               for p in archivos_python() if p.parent.name not in ('store',)):
        return None
    codigo = f'import sys\nsys.path.insert(0, {str(REPO.parent)!r})\nimport fuzzython.systems.mamdani'
    r = subprocess.run([sys.executable, '-I', '-B', '-c', codigo], capture_output=True, text=True)
    lineas = r.stderr.strip().splitlines()
    sitio = [re.search(r'File "(.+?)", line (\d+)', l) for l in lineas]
    sitio = [m for m in sitio if m and str(REPO) in m.group(1)]
    if lineas:
        return lineas[-1] + (f'  ({relativo(sitio[-1].group(1))}:{sitio[-1].group(2)})' if sitio else '')


# ------------------------------------------------------------------------------ datos de prueba

def puntos(a, b, n=200):
    return [a + (b - a) * i / n for i in range(n + 1)]


def al_azar(semilla):
    """Casos variados, pero siempre los mismos: el test da igual hoy que mañana."""
    return random.Random(semilla)


def poligono_al_azar(r, n=4, desde=0, hasta=30):
    xs = sorted(r.sample(range(desde, hasta + 1), n))
    ys = [round(r.random(), 2) for _ in xs]
    ys[r.randrange(n)] = 1.0
    return tuple(zip(map(float, xs), ys))


def una_salida(conjuntos, regla_por_conjunto, metodo='COG', default=float('nan'), **bloque_kw):
    """Mamdani con la variable de salida `o` y los conjuntos dados. Devuelve temp -> resultado."""
    s = escenario()
    adjs = []
    for i, c in enumerate(conjuntos):
        s[f'k{i}'] = fz('Adjective')(f'k{i}', c)
        adjs.append(s[f'k{i}'])
    s['o'] = var('o', *adjs, defuzzification=metodo, default=default)
    m = mamdani([f'if {si} then o is k{i}' for i, si in enumerate(regla_por_conjunto)], s, **bloque_kw)
    return lambda temp: numero(m.compute({'temp': temp}))


COLD, NORMAL, HOT = pl((0, 1), (15, 1), (20, 0)), pl((15, 0), (20, 1), (30, 1), (35, 0)), pl((30, 0), (35, 1), (40, 1))
SHORT, USUAL, LARGE = pl((0, 1), (10, 1), (15, 0)), pl((10, 0), (15, 1), (25, 1), (30, 0)), pl((25, 0), (30, 1), (40, 1))


def sample_real(temp):
    """El resultado de sample.py calculado sin fuzzython."""
    fuerzas = [(SHORT, 0.5 * max(COLD(temp), NORMAL(temp))), (USUAL, NORMAL(temp)), (LARGE, HOT(temp))]
    return cog(agregado(fuerzas), 0, 40, 8000)


def sigue_igual(c):
    """Cosas que ya iban bien antes de tocar nada, y que ningún arreglo debe cambiar."""
    for temp in (5, 18, 25, 33, 38):
        c.da(f'el ejemplo de sample.py con temp = {temp}', lambda: mamdani().compute({'temp': temp}), sample_real(temp), 1e-3)
    m = mamdani()
    for temp in (38, 5, 33, 38):
        c.da(f'el mismo sistema usado varias veces, ahora con temp = {temp}', lambda: m.compute({'temp': temp}),
             sample_real(temp), 1e-3)
    c.da('Sugeno: 0.4 de temp*0.3+1 y 0.6 de temp*0.6+2, con temp = 33', lambda: sugeno(
        ['if temp is normal then z = temp*0.3 + 1', 'if temp is hot then z = temp*0.6 + 2']).compute({'temp': 33}), 17.44)
    c.da('Tsukamoto con temp = 33', lambda: tsukamoto(
        ['t:if temp is cold then tm is short', 't:if temp is normal then tm is large with 0.5',
         't:if temp is hot then tm is large']).compute({'temp': 33}), 20.0, 1e-4)
    P = fz('Polygon')
    a, b = ((0, 0), (4, 1), (8, 0)), ((2, 0), (6, 1), (10, 0))
    xs = puntos(0, 10)
    c.curva('un triángulo', lambda: P(*a), pl(*a), xs)
    c.curva('la unión MAX de dos triángulos', lambda: P(*a).union(P(*b)), lambda x: max(pl(*a)(x), pl(*b)(x)), xs)
    c.curva('la intersección MIN de dos triángulos', lambda: P(*a).intersect(P(*b)), lambda x: min(pl(*a)(x), pl(*b)(x)), xs)
    c.da('COG del triángulo (0,0) (3,1) (9,0)', lambda: P((0, 0), (3, 1), (9, 0)).COG(), 4.0)
    c.curva('una S completa', lambda: fz('SFunction')((0, 0), 5, (10, 1)), s_curva(0, 10), xs)
    c.curva('una Z completa', lambda: fz('ZFunction')((0, 0), 5, (10, 1)), lambda x: 1 - s_curva(0, 10)(x), xs)
    c.da('Gaussian(5, 2) en su centro', lambda: fz('Gaussian')(5, 2)(5), 1.0)
    c.da('un FCL Mamdani correcto con temp = 38', lambda: fcl().compute({'temp': 38}), 101 / 3, 1e-3)
    c.da('un FCL Sugeno correcto, temp*0.6 + 2 con temp = 38',
         lambda: fcl('RULE 1: IF temp IS hot THEN temp*0.6 + 2;', tipo='_SUGENO_').compute({'temp': 38}), 24.8)


# ------------------------------------------------------------------------------ gramática FCL

def _sin_comentarios(g):
    g = re.sub(r"'(?:\\.|[^'\\])*'|/\*.*?\*/|//[^\n]*", lambda m: m.group(0) if m.group(0)[0] == "'" else ' ', g, flags=re.S)
    return g.replace('\r', '')


def _separar_acciones(g):
    """Devuelve (gramática sin los trozos de Python entre llaves, lista de esos trozos)."""
    fuera, dentro, nivel, i, trozo = [], [], 0, 0, ''
    while i < len(g):
        if nivel == 0 and g[i] == "'":
            m = re.compile(r"'(?:\\.|[^'\\])*'").match(g, i)
            if m:
                fuera.append(m.group(0)); i = m.end(); continue
        if g[i] == '{':
            nivel += 1
            if nivel == 1:
                trozo = ''; i += 1; continue
        elif g[i] == '}':
            nivel -= 1
            if nivel == 0:
                dentro.append(trozo); i += 1; continue
        if nivel:
            trozo += g[i]
        else:
            fuera.append(g[i])
        i += 1
    return ''.join(fuera), dentro


def _plano(t):
    return re.sub(r'[\s()]', '', t)


def sin_regenerar():
    """Reglas de FCL.g que no coinciden con lo que hay en los archivos generados (lista vacía = van a la par)."""
    fuera, acciones = _separar_acciones(_sin_comentarios(leer('store/FCL.g')))
    parser, lexer = leer('store/FCLParser.py'), leer('store/FCLLexer.py')
    generado = {}
    for m in re.finditer(r'FCL\.g:\d+:1: (\w+)(.*?)$', parser, re.M):
        generado[m.group(1)] = _plano(m.group(1) + m.group(2))
    for m in re.finditer(r'# \$ANTLR start "?(\w+)"?(.*?)# \$ANTLR end', lexer, re.S):
        cuerpo = re.search(r'FCL\.g:\d+:\d+: (.*?)$', m.group(2), re.M)
        if cuerpo:
            generado['lexer ' + m.group(1)] = _plano(cuerpo.group(1))
    malas = []
    reglas = re.sub(r'options\s*;?|greedy=false;\s*:?|\$channel=HIDDEN;|@\w+(::\w+)?|->\s*\w+', ' ', fuera)
    for m in re.finditer(r"(?:^|\n)\s*(fragment\s+)?(\w+)((?:'(?:\\.|[^'\\])*'|[^;'])*);", reglas):
        nombre, resto = m.group(2), m.group(3)
        if nombre.isupper() or nombre.rstrip('_').isupper():
            texto, clave = _plano(resto).lstrip(':'), 'lexer ' + nombre
            if nombre in ('COMMENT', 'WS'):
                continue
        else:
            texto, clave = _plano(nombre + resto + ';'), nombre
        if clave in generado and generado[clave] != texto:
            malas.append(nombre)
    todo = re.sub(r'\s', '', parser)
    for a in acciones:
        for linea in a.splitlines():
            linea = re.sub(r'\s', '', linea)
            if linea.startswith(('language=', 'greedy=')):
                continue
            if linea and '$' not in linea and '#' not in linea and linea not in todo:
                malas.append(linea[:60])
    return malas
