# A9 · En FCL, los nombres de variables y términos chocan entre sí.
# Se ejecuta tal cual: python3 tests/A9.py
from _capas import *

p = Problema('A9', 'En FCL, los nombres de variables y términos chocan entre sí', clases=['load_from_string', 'MamdaniSystem'])

SUBE, BAJA = '(0, 0) (10, 1)', '(0, 1) (10, 0)'
MIRAR = [('store/FCL.g', 'self.scope[variable.name'), ('store/FCL.g', '{p = Predicate('), ('store/FCL.g', 'res.append(Predicate(')]
PEGADOS = 'La variable y el término se guardan pegados: ab + c y a + bc dan la misma clave, «abc», y el último borra al anterior. La clave tiene que ' \
          'conservar los dos nombres por separado.'


def sistema(entradas, salidas, reglas, tipo=''):
    """entradas y salidas: {variable: {término: puntos}}"""
    bloques = lambda palabra, vs, cola='': '\n'.join(
        f'{palabra} {v}\n' + '\n'.join(f' TERM {t} := {ps};' for t, ps in ts.items()) + f'\n{cola}END_{palabra}' for v, ts in vs.items())
    return cargar_fcl(f'FUNCTION_BLOCK {tipo} f\nVAR_INPUT {" ".join(v + ": REAL;" for v in entradas)} END_VAR\n'
                      f'VAR_OUTPUT {" ".join(v + ": REAL;" for v in salidas)} END_VAR\n'
                      f'{bloques("FUZZIFY", entradas)}\n{bloques("DEFUZZIFY", salidas, " METHOD: COG;" + chr(10) + " DEFAULT := -1;" + chr(10))}\n'
                      'RULEBLOCK b\n AND: MIN;\n ACT: MIN;\n ACCU: MAX;\n' + '\n'.join(f' RULE {i}: {r};' for i, r in enumerate(reglas, 1))
                      + '\nEND_RULEBLOCK\nEND_FUNCTION_BLOCK')


def pistas(*mas):
    malas = sin_regenerar()
    r = [(cond, 'La gramática FCL.g y los archivos generados no coinciden. Falta regenerarlos con ANTLR.') for cond in (lambda r: True, Exception)] if malas else []
    return [*r, *mas, (KeyError, 'Se busca un término con una clave y se guarda con otra. Hay cinco líneas que cambiar a la vez: una guarda y cuatro buscan.'),
            ('valueerror', 'La lectura falla: seguramente se busca un término con una clave y se guarda con otra. Hay cinco líneas que cambiar a la vez.'),
            ('none', 'No se ha podido leer el FCL. Seguramente se busca un término con una clave y se guarda con otra: hay cinco líneas que cambiar a la vez.')]


R = {'o': {'r': SUBE}}
REAL = cog(pl((0, 0), (10, 1)), 0, 10)


@p.capa('ab + c y a + bc son cosas distintas', PEGADOS, mirar=MIRAR)
def _(c):
    dos = {'ab': {'c': SUBE}, 'a': {'bc': BAJA}}
    OTRO = (-1, PEGADOS)
    for regla, valores in (('IF ab IS c THEN o IS r', {'ab': 10, 'a': 10}), ('IF a IS bc THEN o IS r', {'ab': 0, 'a': 0})):
        for orden in (dos, dict(reversed(dos.items()))):
            c.da(f'{regla}, con {valores} (declaradas en el orden {", ".join(orden)})', lambda: sistema(orden, R, [regla]).compute(valores), REAL, 1e-3, pistas(OTRO))


@p.capa('Un término no se confunde con una variable',
        'temp + o da «tempo», igual que la variable tempo, y uno borra al otro.', mirar=MIRAR[:1])
def _(c):
    vs = {'temp': {'o': SUBE}, 'tempo': {'rapido': SUBE}}
    for orden in (vs, dict(reversed(vs.items()))):
        c.da('variable temp con término o, junto a la variable tempo', lambda: sistema(orden, R, ['IF tempo IS rapido AND temp IS o THEN o IS r']).compute(
            {'temp': 10, 'tempo': 10}), REAL, 1e-3, pistas())
    c.da('una variable y un término con el mismo nombre', lambda: sistema({'x': {'x': SUBE}}, R, ['IF x IS x THEN o IS r']).compute({'x': 10}), REAL, 1e-3, pistas())


@p.capa('El separador no puede ser parte de un nombre',
        'Se han separado los dos nombres con un carácter que también puede aparecer en ellos, como el guion bajo. Con la pareja de nombres no pasa.', mirar=MIRAR[:1])
def _(c):
    for sep in ('_', '__'):
        vs = {f'a{sep}b': {'c': SUBE}, 'a': {f'b{sep}c': BAJA}}
        c.da(f'variable a{sep}b con término c, y variable a con término b{sep}c', lambda: sistema(vs, R, [f'IF a{sep}b IS c THEN o IS r']).compute(
            {f'a{sep}b': 10, 'a': 10}), REAL, 1e-3)


@p.capa('En todas las partes de una regla',
        'En la condición va bien, pero en otra parte de la regla no. Los términos se buscan en cuatro líneas distintas.', mirar=[('store/FCL.g', "(',' var_=IDENTIFIER"), *MIRAR])
def _(c):
    ent = {'e': {'si': SUBE}}
    sal = {'ab': {'c': SUBE}, 'a': {'bc': BAJA}}
    for regla, v_ab, v_a in (('IF e IS si THEN ab IS c, a IS bc', REAL, 10 - REAL), ('IF e IS si THEN a IS bc, ab IS c', REAL, 10 - REAL)):
        for v, n in ((v_ab, 'ab'), (v_a, 'a')):
            c.da(f'dos conclusiones, «{regla}»: resultado de {n}', lambda: sistema(ent, sal, [regla]).compute({'e': 10})['b'][n], v, 1e-3, pistas())
    dos = {'ab': {'c': SUBE}, 'a': {'bc': BAJA}}
    c.da('con NOT: «IF ab IS NOT c»', lambda: sistema(dos, R, ['IF ab IS NOT c THEN o IS r']).compute({'ab': 0, 'a': 10}), REAL, 1e-3, pistas())
    c.da('con OR y paréntesis', lambda: sistema(dos, R, ['IF (ab IS c OR a IS bc) AND ab IS c THEN o IS r']).compute({'ab': 10, 'a': 10}), REAL, 1e-3, pistas())
    c.da('en un sistema Tsukamoto', lambda: sistema(dos, R, ['IF ab IS c THEN o IS r'], '_TSUKAMOTO_').compute({'ab': 10, 'a': 10}), 10, 1e-3, pistas())
    c.da('en un sistema Sugeno', lambda: sistema(dos, R, ['IF ab IS c THEN ab + 1'], '_SUGENO_').compute({'ab': 10, 'a': 10}), 11, 1e-9, pistas())


@p.capa('Treinta sistemas con nombres enrevesados', 'Alguna combinación de nombres sigue chocando.', mirar=MIRAR)
def _(c):
    r = al_azar(9)
    trozos = ['a', 'ab', 'aba', 'b', 'ba', 'bab', 'a_b', 'abab']
    for i in range(30):
        nombres = r.sample(trozos, 3)
        entradas = {v: {t: r.choice([SUBE, BAJA]) for t in r.sample(trozos, 3)} for v in nombres}
        valores = {v: r.choice([2, 4, 5, 7, 9]) for v in nombres}
        elegido = r.choice(nombres)
        t = r.choice(list(entradas[elegido]))
        w = valores[elegido] / 10 if entradas[elegido][t] == SUBE else 1 - valores[elegido] / 10
        c.da(f'variables {", ".join(nombres)}; regla IF {elegido} IS {t}', lambda: sistema(entradas, {'salida': {'r': SUBE}}, [f'IF {elegido} IS {t} THEN salida IS r']).compute(valores),
             cog(lambda x: min(x / 10, w), 0, 10), 1e-3, pistas())


@p.capa('El cambio está en la gramática, no solo en el parser',
        'Funciona, pero el cambio está hecho solo en FCLParser.py, que es un archivo generado. La próxima vez que se genere se perderá.',
        mirar=[('store/FCL.g', 'self.scope[variable.name'), ('store/FCLParser.py', 'self.scope[variable.name')])
def _(c):
    c.cumple('comparar store/FCL.g con los archivos generados', lambda: 'no coinciden: ' + ', '.join(sin_regenerar()[:4]) if sin_regenerar() else None, 'que coincidan')


p.ejecutar()
