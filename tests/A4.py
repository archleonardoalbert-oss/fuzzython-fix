# A4 · membership da el valor de otra clase.
# Se ejecuta tal cual: python3 tests/A4.py
from _capas import *

p = Problema('A4', 'membership da el valor de otra clase', clases=['FuzzySet', 'SFunction', 'ZFunction', 'Singleton', 'Interval'])

FORMAS = {'Polygon': ((0, 0), (5, 1), (10, 0)), 'Triangular': ((0, 0), (5, 1), (10, 0)), 'Trapezoid': ((0, 0), (2, 1), (6, 1), (10, 0)),
          'Gaussian': (5, 2), 'SFunction': ((0, 0), 5, (10, 1)), 'ZFunction': ((0, 0), 5, (10, 1)), 'Singleton': (3, 0.8)}
XS = [*puntos(-1, 11, 48), 3]
ALIAS = 'La línea «membership = __call__» se ejecuta una sola vez, al leer la clase, y se queda con la función que hay en ese momento. Las ' \
        'clases hijas que cambian __call__ siguen con el membership de la madre.'


def crear(nombre):
    if nombre == 'Gamma':
        return fz('Gamma')(2, 0.5, fz('Interval')(0, 10))
    return fz(nombre)(*FORMAS[nombre])


def iguales(c, que, conjunto, pistas=()):
    def f():
        k = conjunto()
        for x in XS:
            if abs(k(x) - k.membership(x)) > 1e-12:
                return f'en x = {x:g}, conjunto(x) da {k(x):.3g} y membership(x) da {k.membership(x):.3g}'
    return c.cumple(que, f, 'que conjunto(x) y membership(x) den lo mismo', pistas)


@p.capa('ZFunction y Singleton', ALIAS, mirar=[('fsets/fuzzy_set.py', 'membership = __call__'), ('fsets/sfunction.py', 'membership = __call__')])
def _(c):
    c.da('ZFunction((0,0), 5, (10,1)).membership(8)', lambda: crear('ZFunction').membership(8), 0.08, 1e-9, [
        (0.92, 'Es el valor de la S. ZFunction hereda el membership de SFunction: la línea de sfunction.py sigue ahí.')])
    c.da('Singleton(3, 0.8).membership(3)', lambda: crear('Singleton').membership(3), 0.8, 1e-9, [
        (0, 'Es el valor de FuzzySet, que devuelve 0. Singleton hereda el membership de la clase madre.')])


@p.capa('Todas las formas de la librería', 'Al cambiarlo, alguna forma se ha quedado con otro valor.', mirar=['fsets/'])
def _(c):
    for n in [*FORMAS, 'Gamma']:
        iguales(c, f'{n}: comparar conjunto(x) con membership(x) en 50 puntos', lambda: crear(n))
    iguales(c, 'un FuzzySet hecho con una función', lambda: fz('FuzzySet')(lambda x: x / 20 + 0.1, fz('Interval')(0, 10)))
    iguales(c, 'una ZFunction ya cortada a 0.5', lambda: crear('ZFunction').minimize(0.5))


@p.capa('Clases nuevas, hechas por quien usa la librería',
        'Las clases de la librería van bien, pero la trampa sigue puesta para quien herede de ellas.', mirar=[('fsets/fuzzy_set.py', 'membership = __call__')])
def _(c):
    for n in ('FuzzySet', *FORMAS, 'Gamma'):
        def nueva():
            madre = fz(n)
            hija = type('Hija', (madre,), {'__call__': lambda self, x: 0.123})
            if n == 'FuzzySet':
                return hija(None, fz('Interval')(0, 10))
            if n == 'Gamma':
                return hija(2, 0.5, fz('Interval')(0, 10))
            return hija(*FORMAS[n])
        archivo = {'FuzzySet': 'fuzzy_set'}.get(n, n.lower())
        iguales(c, f'una clase que hereda de {n} y solo cambia __call__', nueva, [
            (str, f'En fsets/{archivo}.py queda una línea «membership = __call__». Funciona para {n}, pero no para sus hijas.')])


@p.capa('Las entradas difusas dan el grado correcto',
        'membership ya está bien, pero el grado de una entrada difusa no.', mirar=[('fsets/fuzzy_set.py', 'def fuzzify_with')])
def _(c):
    z = lambda: fz('Adjective')('z', crear('ZFunction'))
    for x in (2, 5, 8):
        v = 1 - s_curva(0, 10)(x)
        c.da(f'adjetivo ZFunction con entrada {x}', lambda: z().membership(x), v, 1e-9)
        c.da(f'el mismo con entrada Singleton({x})', lambda: z().membership(fz('Singleton')(x)), v, 1e-9)
        c.da(f'el mismo con un triángulo muy estrecho en {x}', lambda: z().membership(fz('Triangular')((x - .01, 0), (x, 1), (x + .01, 0))), v, 0.01)

    def sistema(entrada):
        s = escenario()
        s['bajo'] = fz('Adjective')('bajo', crear('ZFunction'))
        s['temp'] = var('temp', s['bajo'])
        return mamdani(['if temp is bajo then tm is large'], s).compute({'temp': entrada})
    real = cog(lambda x: min(LARGE(x), 0.08), 25, 40)
    c.da('un Mamdani con entrada 8', lambda: sistema(8), real, 1e-3)
    c.da('el mismo con entrada Singleton(8)', lambda: sistema(fz('Singleton')(8)), real, 1e-3)


p.ejecutar()
