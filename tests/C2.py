# C2 · Ningún sistema calcula, porque time.clock ya no existe.
# Se ejecuta tal cual: python3 tests/C2.py
from _capas import *

p = Problema('C2', 'Ningún sistema calcula, porque time.clock ya no existe')


def limpio(codigo):
    """Lo ejecuta en un Python nuevo, sin el reloj de repuesto que usan los demás tests."""
    r = aislado(codigo, parche_clock=False)
    if r.returncode:
        raise Falla(r.stderr.strip().splitlines()[-1])
    return r.stdout.strip()


RELOJ = [("has no attribute 'clock'", 'Sigue habiendo una llamada a time.clock. Son dos: una antes de calcular y otra '
                                      'después.'),
         ("module 'time' has no attribute", 'El módulo time no tiene ese reloj: el nombre está mal escrito.'),
         ("name 'time' is not defined", 'Falta importar el módulo time donde se usa.')]
TIMER = '''
import importlib
try:
    timer = importlib.import_module(('fuzzython.' if MODO == 'paquete' else '') + 'utils').timer
except (ImportError, AttributeError):
    print('SIN TIMER'); sys.exit()
'''
TIMER = TIMER.replace('MODO', repr(MODO))


@p.capa('El cronómetro (timer) funciona por separado',
        'timer envuelve a otra función para medir cuánto tarda. Tiene que devolver lo mismo que devuelve ella.',
        mirar=[('utils.py', 'start ='), ('utils.py', 'elapsed =')])
def _(c):
    def suma():
        r = limpio(TIMER + "r = timer('prueba')(lambda a, b=1: a + b)(2, b=5)\nprint('DEVUELVE', r)")
        if 'SIN TIMER' not in r and 'DEVUELVE 7' not in r:
            return r.splitlines()[-1]
    c.cumple('una función que suma 2 + 5, envuelta en timer', suma, '7', pistas=RELOJ, t=60)

    def medida():
        r = limpio(TIMER + "import time\ntimer('prueba')(lambda: time.sleep(0.2))()")
        m = re.search(r'(-?[\d.]+(?:e-?\d+)?)\s*s\b', r)
        if m and not 0.15 < float(m.group(1)) < 2:
            return f'{m.group(1)} segundos'
    c.cumple('cronometrar una espera de 0.2 segundos', medida, 'unos 0.2 segundos', t=60, pistas=[*RELOJ,
             (str, 'Las dos lecturas no son del mismo reloj, así que al restarlas sale un tiempo sin sentido.')])


@p.capa('Los tres tipos de sistema calculan',
        'timer funciona, pero algún sistema sigue sin calcular.',
        mirar=['systems/mamdani.py', 'systems/sugeno.py', 'systems/tsukamoto.py'])
def _(c):
    num = lambda codigo: lambda: float(limpio(codigo).splitlines()[-1])
    c.da('Mamdani, el ejemplo de sample.py con temp = 33',
         num("print(numero(mamdani().compute({'temp': 33})))"), sample_real(33), 1e-3, RELOJ, t=60)
    c.da('Sugeno, temp*0.6 + 2 con temp = 38',
         num("print(numero(sugeno(['if temp is hot then z = temp*0.6 + 2']).compute({'temp': 38})))"), 24.8, 1e-9, RELOJ, t=60)
    c.da('Tsukamoto con temp = 33',
         num("print(numero(tsukamoto(['t:if temp is cold then tm is short', 't:if temp is normal then tm is large with 0.5', "
             "'t:if temp is hot then tm is large']).compute({'temp': 33})))"), 20.0, 1e-4, RELOJ, t=60)


@p.capa('No queda ningún time.clock en la librería',
        'Los sistemas ya calculan, pero queda un time.clock en código que se usa menos. Fallará el día que se ejecute.')
def _(c):
    def buscar():
        usos = [f'{relativo(f)}:{n.lineno}' for f in archivos_python() for n in ast.walk(ast.parse(f.read_bytes()))
                if (isinstance(n, ast.Attribute) and n.attr == 'clock')
                or (isinstance(n, ast.ImportFrom) and n.module == 'time' and any(a.name == 'clock' for a in n.names))]
        if usos:
            return 'está en ' + ', '.join(usos)
    c.cumple('buscar time.clock en todos los archivos .py', buscar, 'que no aparezca')


p.ejecutar()
