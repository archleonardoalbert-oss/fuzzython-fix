# C1 · La librería no se puede instalar ni importar como paquete.
# Se ejecuta tal cual: python3 tests/C1.py   (tarda unos segundos: hace una instalación de prueba)
import importlib.util
import shutil
import tempfile

from _capas import *

p = Problema('C1', 'No se puede instalar ni importar como paquete')
p.capas.clear()          # aquí no poder importar la librería es justo el problema, así que se mira por partes

INTERNOS = {'adjective', 'variable', 'interval', 'utils', 'predicate', 'ruleblock',
            'fsets', 'norms', 'operators', 'rules', 'store', 'systems'}
TODO = '''
import importlib, sys, time
if not hasattr(time, 'clock'): time.clock = time.perf_counter      # eso es C2, no C1
RUTAS = {rutas!r}
def fz(n):
    import fuzzython
    return getattr(fuzzython, n, None) or getattr(importlib.import_module('fuzzython.' + RUTAS[n]), n)
def var(n, *a, **k): return fz('Variable')(n, 'u', *a, **k)
'''
USOS = {  # cada uno pasa por algún import escondido dentro de una función
    'un sistema Mamdani completo': '''
A, P = fz('Adjective'), fz('Polygon')
s = dict(hot=A('hot', P((30, 0), (35, 1), (40, 1))), large=A('large', P((25, 0), (30, 1), (40, 1))))
s['temp'] = var('temp', s['hot']); s['tm'] = var('tm', s['large'], defuzzification='COG', default=0)
b = fz('RuleBlock')('b'); b.add_rules('if temp is hot then tm is large', scope=s)
r = fz('MamdaniSystem')('m', b).compute({'temp': 38})['b']['tm']
assert abs(r - 101/3) < 1e-3, f'da {r} en vez de 33.667' ''',
    'un sistema Sugeno con «and» y «not»': '''
A, P = fz('Adjective'), fz('Polygon')
s = dict(hot=A('hot', P((30, 0), (35, 1), (40, 1))), cold=A('cold', P((0, 1), (15, 1), (20, 0))))
s['temp'] = var('temp', s['hot'], s['cold'])
b = fz('RuleBlock')('b'); b.add_rules('if temp is hot and temp is not cold then z = temp*0.6 + 2', scope=s)
r = fz('SugenoSystem')('m', b).compute({'temp': 38})['b']
assert abs(r - 24.8) < 1e-9, f'da {r} en vez de 24.8' ''',
    'un sistema Tsukamoto': '''
A, P = fz('Adjective'), fz('Polygon')
s = dict(hot=A('hot', P((30, 0), (35, 1), (40, 1))), large=A('large', P((15, 0), (25, 1), (40, 1))))
s['temp'] = var('temp', s['hot']); s['tm'] = var('tm', s['large'])
b = fz('RuleBlock')('b'); b.add_rules('t:if temp is hot then tm is large', scope=s)
fz('TsukamotoSystem')('m', b).compute({'temp': 33})''',
    'una entrada difusa y una salida COGS': '''
A, P, S = fz('Adjective'), fz('Polygon'), fz('Singleton')
s = dict(hot=A('hot', P((30, 0), (35, 1), (40, 1))), uno=A('uno', S(7)))
s['temp'] = var('temp', s['hot']); s['o'] = var('o', s['uno'], defuzzification='COGS', default=0)
b = fz('RuleBlock')('b'); b.add_rules('if temp is hot then o is uno', scope=s)
r = fz('MamdaniSystem')('m', b).compute({'temp': S(38)})['b']['o']
assert abs(r - 7) < 1e-9, f'da {r} en vez de 7' ''',
    'una norma guardada en su propio archivo (norms/max1.py)': '''
f = fz('get_norm')('MAX1')
assert callable(f), 'get_norm no la encuentra' ''',
    'leer un FCL': '''
sys.path.append({vendor!r})
r = fz('load_from_string')({fcl!r})
assert r is not None, 'load_from_string devuelve None'
r = r.compute({{'temp': 38}})['b']['tm']
assert abs(r - 101/3) < 1e-3, f'da {{r}} en vez de 33.667' '''.format(vendor=str(VENDOR), fcl=texto_fcl()),
}


def base():
    for b in (REPO / 'src', REPO.parent, REPO):
        if (b / 'fuzzython' / '__init__.py').is_file():
            return b
    raise Falla('no hay ninguna carpeta fuzzython/ con su __init__.py')


def python(codigo, *rutas):
    """Un Python nuevo, en una carpeta vacía, que solo ve `rutas`. Devuelve None o la causa del fallo."""
    pre = 'import sys\nsys.dont_write_bytecode = True\n' + ''.join(f'sys.path.insert(0, {str(r)!r})\n' for r in reversed(rutas))
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([sys.executable, '-I', '-c', pre + TODO.format(rutas=RUTAS) + codigo], cwd=d,
                           capture_output=True, text=True, timeout=100)
    if r.returncode == 0:
        return None
    lineas = r.stderr.strip().splitlines()
    sitios = [m for l in lineas if (m := re.search(r'File "(.+?)", line (\d+)', l)) and '<' not in m.group(1)]
    return lineas[-1] + (f'  (en {relativo(sitios[-1].group(1))}:{sitios[-1].group(2)})' if sitios else '')


def import_pendientes():
    """Los import que siguen pidiendo un módulo interno por su nombre suelto."""
    malos = []
    for f in archivos_python():
        if f.name == 'setup.py':
            continue
        for n in ast.walk(ast.parse(f.read_bytes())):
            nombres = []
            if isinstance(n, ast.ImportFrom) and n.level == 0:
                nombres = [n.module or '']
            elif isinstance(n, ast.Import):
                nombres = [a.name for a in n.names]
            elif isinstance(n, ast.Call) and getattr(n.func, 'id', getattr(n.func, 'attr', '')) in ('__import__', 'import_module'):
                nombres = [c.value for c in ast.walk(n.args[0]) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
            malos += [f'{relativo(f)}:{n.lineno}' for x in nombres if x.split('.')[0] in INTERNOS]
    return malos


@p.capa('Los imports internos dicen que son de este paquete',
        'Un import como «from rules.rule import ...» busca una carpeta rules en cualquier parte del equipo. Tiene '
        'que decir que es la de este paquete: con puntos delante, o empezando por fuzzython.')
def _(c):
    def mirar(filtro, resto=''):
        malos = [m for m in import_pendientes() if filtro(m)]
        if malos:
            return f'{len(malos)} sin cambiar: ' + ', '.join(malos[:6]) + (' ...' if len(malos) > 6 else '') + resto
    todos_los_demas = lambda m: 'sample.py' not in m and 'FCLParser' not in m
    c.cumple('buscar imports internos en todos los archivos .py', lambda: mirar(todos_los_demas), 'ninguno pendiente')
    c.cumple('buscar imports internos en store/FCLParser.py', lambda: mirar(lambda m: 'FCLParser' in m), 'ninguno pendiente',
             pistas=[(str, 'Quedan los imports del parser que genera ANTLR. Salen de store/FCL.g: hay que cambiarlos en '
                           'los dos sitios.')])
    c.cumple('buscar imports internos en sample.py', lambda: mirar(lambda m: 'sample.py' in m), 'ninguno pendiente',
             pistas=[(str, 'sample.py es un ejemplo de uso: tiene que importar desde fuzzython, como haría cualquiera '
                           'que use la librería.')])

    def gramatica():
        malos = [i for i, l in enumerate(leer('store/FCL.g').splitlines(), 1)
                 if (m := re.match(r'\s*(?:from|import)\s+(\w+)|.*(?:__import__|import_module)\(\s*[\'"](\w+)', l))
                 and (m.group(1) or m.group(2)) in INTERNOS]
        if malos:
            return 'líneas ' + ', '.join(map(str, malos))
    c.cumple('buscar imports internos en store/FCL.g', gramatica, 'ninguno pendiente',
             pistas=[(str, 'FCLParser.py ya está cambiado, pero la gramática de la que sale no. La próxima vez que se '
                           'genere volverán los imports antiguos.')])


@p.capa('Se importa como «fuzzython» desde cualquier carpeta',
        'Los imports están cambiados, pero alguno apunta a donde no es. Con un punto se mira en la carpeta del propio '
        'archivo; con dos, en la de arriba.')
def _(c):
    for n in RUTAS:
        codigo = f'fz({n!r})' if 'load' not in n else f'sys.path.append({str(VENDOR)!r}); fz({n!r})'
        c.cumple(f'importar {n} desde fuzzython', lambda: python(codigo, base()), 'que se importe', t=100)


@p.capa('También funcionan los imports escondidos dentro de funciones',
        'Hay imports que solo se ejecutan al usar ciertas partes (reglas, normas, FCL, entradas difusas). Al importar '
        'el paquete no se nota que fallan.')
def _(c):
    for nombre, codigo in USOS.items():
        c.cumple(nombre, lambda: python(codigo, base()), 'que funcione', t=100, pistas=[
            ('norma', 'get_norm carga las normas de otros archivos con un import construido con texto. No se encuentra '
             'buscando «from»: está al final de norms/norms.py.'),
            ('no la encuentra', 'get_norm carga las normas de otros archivos con un import construido con texto. No se '
             'encuentra buscando «from»: está al final de norms/norms.py.')])


@p.capa('No se confunde con archivos de quien la usa',
        'Si quien usa la librería tiene un archivo propio llamado, por ejemplo, utils.py, fuzzython coge ese en vez del '
        'suyo. Queda algún import sin puntos.')
def _(c):
    with tempfile.TemporaryDirectory() as d:
        for n in INTERNOS:
            Path(d, n + '.py').write_text('raise ImportError("este archivo es del usuario")\n')
        for nombre, codigo in USOS.items():
            c.cumple(f'{nombre}, con archivos propios llamados utils.py, rules.py, store.py...',
                     lambda: python(codigo, d, base()), 'que funcione igual', t=100)


INSTALADO = {}


def pip(origen, destino):
    """Instala una copia en una carpeta temporal, sin tocar el Python del equipo."""
    orden = [sys.executable, '-m', 'pip', 'install', '-q', '--no-deps', '--disable-pip-version-check', '--target', str(destino)]
    r = None
    if importlib.util.find_spec('setuptools'):               # así no hace falta conexión
        r = subprocess.run([*orden, '--no-build-isolation', str(origen)], capture_output=True, text=True, timeout=200)
    if r is None or r.returncode:
        r2 = subprocess.run([*orden, str(origen)], capture_output=True, text=True, timeout=200)
        r = r2 if r is None or r2.returncode == 0 or 'connection' not in r2.stderr.lower() else r
    if r.returncode:
        lineas = [l.strip() for l in r.stderr.splitlines() if l.strip()]
        utiles = [l for l in lineas if re.search(r'\w+(Error|Exception): ', l)] or [l for l in lineas if 'error' in l.lower()] or lineas
        return 'pip no puede: ' + utiles[-1][:220]


@p.capa('pip instala un único paquete llamado fuzzython',
        'setup.py no describe bien el paquete. Tiene que declarar fuzzython y sus seis subpaquetes, y decir en qué '
        'carpeta está cada uno.', mirar=[('setup.py', 'packages')])
def _(c):
    tmp = Path(tempfile.mkdtemp(prefix='fuzzython_c1_'))
    INSTALADO['tmp'] = tmp
    shutil.copytree(REPO, tmp / 'copia' / 'fuzzython', ignore=shutil.ignore_patterns('.git', '__pycache__', 'build', '*.egg-info'))
    if not c.cumple('pip install de una copia, en una carpeta temporal', lambda: pip(tmp / 'copia' / 'fuzzython', tmp / 'sitio'),
                    'que termine bien', t=400):
        return
    nombres = sorted(x.name for x in (tmp / 'sitio').iterdir())
    paquetes = [n for n in nombres if not n.endswith(('.dist-info', '.egg-info')) and n not in ('bin', '__pycache__')]
    c.cumple('mirar qué ha instalado', lambda: None if paquetes == ['fuzzython'] else 'ha instalado: ' + (', '.join(paquetes) or 'nada'),
             'solo la carpeta fuzzython', pistas=[
        (lambda r: 'fsets' in r, 'find_packages() busca carpetas dentro de donde está setup.py, y encuentra las seis '
                                 'sueltas. No sabe que la carpeta que las contiene es el paquete.')])

    def completo():
        aqui = {str(f.relative_to(base() / 'fuzzython')) for f in archivos_python() if f.is_relative_to(base() / 'fuzzython')}
        faltan = sorted(aqui - {str(f.relative_to(tmp / 'sitio' / 'fuzzython')) for f in (tmp / 'sitio' / 'fuzzython').rglob('*.py')}
                        - {'setup.py', 'sample.py'})
        if faltan:
            return f'faltan {len(faltan)} archivos: ' + ', '.join(faltan[:5])
    c.cumple('comparar los archivos instalados con los del repo', completo, 'que estén todos')

    def distutils():
        malos = [n.lineno for n in ast.walk(ast.parse((REPO / 'setup.py').read_bytes()))
                 if (isinstance(n, ast.ImportFrom) and (n.module or '').startswith('distutils'))
                 or (isinstance(n, ast.Import) and any(a.name.startswith('distutils') for a in n.names))]
        if malos:
            return f'setup.py usa distutils en la línea {malos[0]}'
    if (REPO / 'setup.py').is_file():
        c.cumple('mirar si setup.py usa distutils', distutils, 'que use solo setuptools', pistas=[
            (str, 'distutils se retiró en Python 3.12. Hoy funciona porque setuptools pone uno de repuesto.')])

    def licencia():
        meta = next((tmp / 'sitio').glob('*.dist-info')) / 'METADATA'
        m = re.search(r'^License(?:-File)?: (\S+\.txt)$', meta.read_text(errors='replace'), re.M)
        if m and not (REPO / m.group(1)).exists():
            return f'declara {m.group(1)}, que no existe'
    c.cumple('mirar la licencia declarada', licencia, 'que apunte a la que hay', pistas=[
        (str, 'El archivo del repo se llama LICENSE, sin .txt.')])


@p.capa('La copia instalada funciona sola',
        'En el repo funciona, pero la copia instalada no: falta algún archivo o algún import depende de la carpeta '
        'del repo.', mirar=[('setup.py', 'packages')])
def _(c):
    sitio = INSTALADO['tmp'] / 'sitio'
    for nombre, codigo in USOS.items():
        c.cumple(f'{nombre}, con la copia instalada', lambda: python(codigo, sitio), 'que funcione', t=100)


try:
    p.ejecutar(regresion=True)
finally:
    if 'tmp' in INSTALADO:
        shutil.rmtree(INSTALADO['tmp'], ignore_errors=True)
