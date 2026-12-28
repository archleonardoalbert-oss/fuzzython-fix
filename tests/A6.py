# A6 · En ZFunction, los métodos de máximo devuelven el mínimo.
# Se ejecuta tal cual: python3 tests/A6.py
from _capas import *

p = Problema('A6', 'En ZFunction, los métodos de máximo devuelven el mínimo', clases=['ZFunction', 'SFunction', 'MamdaniSystem'])

Z = lambda a=0, b=10: fz('ZFunction')((a, 0), (a + b) / 2, (b, 1))
S = lambda a=0, b=10: fz('SFunction')((a, 0), (a + b) / 2, (b, 1))
METODOS = ('LM', 'RM', 'CM', 'MM')
HEREDA = 'Es el final de la curva, donde vale 0. ZFunction hereda este método de SFunction, y en una S el máximo sí está al final. La Z ' \
         'necesita el suyo.'


@p.capa('El máximo de una Z está al principio', HEREDA, mirar=['fsets/zfunction.py', ('fsets/sfunction.py', 'return self.c[0]')])
def _(c):
    for m in METODOS:
        c.da(f'{m} de ZFunction((0,0), 5, (10,1)), que vale 1 en 0 y 0 en 10', lambda: getattr(Z(), m)(), 0, 0.1, [
            (10, HEREDA), (5, 'Sale el centro de la curva. Dentro de su intervalo, la Z solo vale 1 en el principio.'),
            (lambda r: isinstance(r, tuple), 'Se devuelve el punto entero, y hace falta solo su x.')])


@p.capa('También en Z de otros sitios', 'Con otros valores no sale el principio de la curva.', mirar=['fsets/zfunction.py'])
def _(c):
    for a, b in ((2, 10), (-8, -3), (-5, 5), (20, 60), (0.5, 0.75)):
        for m in METODOS:
            c.da(f'{m} de una Z entre {a} y {b}', lambda: getattr(Z(a, b), m)(), a, (b - a) / 100)


@p.capa('La S sigue teniendo el máximo al final',
        'La Z ya va bien, pero la S se ha estropeado. El cambio va en zfunction.py; sfunction.py no se toca.', mirar=[('fsets/sfunction.py', 'def LM')])
def _(c):
    for a, b in ((0, 10), (-8, -3), (20, 60)):
        for m in METODOS:
            c.da(f'{m} de una S entre {a} y {b}', lambda: getattr(S(a, b), m)(), b, (b - a) / 100)


@p.capa('Una Z cortada tiene el máximo en su parte plana',
        'A6 en sí ya está. Al cortar una Z sale una S, y por eso responden los métodos de la S. Es A1, que va antes.',
        mirar=[('fsets/sfunction.py', 'def _operation(')], falta='A1')
def _(c):
    # Z cortada a 0.5: plana entre 0 y 5
    for m, v in (('LM', 0), ('RM', 5), ('CM', 2.5), ('MM', 2.5)):
        c.da(f'{m} de la Z entre 0 y 10 cortada a 0.5, plana de 0 a 5', lambda: getattr(Z().minimize(0.5), m)(), v, 0.11)


@p.capa('Un Mamdani con salida Z y método de máximo', 'Los métodos van bien por separado, pero el sistema no.', mirar=[('variable.py', 'def defuzzify')])
def _(c):
    plano = 10 * (0.4 / 2) ** 0.5                         # la Z entre 0 y 10 baja de 0.6 en este punto
    for temp, w, esperado in ((38, 1, dict(LM=0, RM=0, CM=0, MM=0)), (33, 0.6, dict(LM=0, RM=plano, CM=plano / 2, MM=plano / 2))):
        for m in METODOS:
            c.da(f'salida Z, método {m}, regla al {w}', lambda: una_salida([Z()], ['temp is hot'], m)(temp), esperado[m], 0.11, [
                (10, HEREDA), (lambda r: r != r, 'Sale el valor por defecto: hay un error escondido (C8).')])


p.ejecutar()
