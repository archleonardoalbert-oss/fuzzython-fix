# A1 · Las curvas S y Z no se recortan al activar una regla.
# Se ejecuta tal cual: python3 tests/A1.py
from _capas import *

p = Problema('A1', 'Las curvas S y Z no se recortan al activar una regla', clases=['SFunction', 'ZFunction', 'MamdaniSystem'])

S = lambda a=0, b=10: fz('SFunction')((a, 0), (a + b) / 2, (b, 1))
Z = lambda a=0, b=10: fz('ZFunction')((a, 0), (a + b) / 2, (b, 1))
s_real = s_curva(0, 10)
z_real = lambda x: 1 - s_real(x)
N = lambda n: fz('get_norm')(n)
XS = puntos(-2, 12, 140)
MIRAR = [('fsets/sfunction.py', 'def _operation(')]
ENTERA = 'La curva sigue subiendo hasta 1: el corte solo se aplica a los dos extremos. Una S cortada ya no es una S, así que no ' \
         'se puede guardar en una SFunction.'


@p.capa('Una S cortada a 0.5 no pasa de 0.5', ENTERA, mirar=MIRAR)
def _(c):
    c.da('SFunction((0,0), 5, (10,1)).minimize(0.5), en x = 8', lambda: S().minimize(0.5)(8), 0.5, 1e-9, [(0.92, ENTERA)])
    c.curva('la misma S cortada, en todos los puntos', lambda: S().minimize(0.5), lambda x: min(s_real(x), 0.5), XS)


@p.capa('Una Z cortada sigue siendo una Z cortada',
        'La S ya se corta bien, pero la Z no. ZFunction hereda el método de SFunction: si ese crea una SFunction, la Z sale '
        'del revés.', mirar=[*MIRAR, 'fsets/zfunction.py'])
def _(c):
    REVES = 'Sale una curva S: la figura del revés. ZFunction hereda el método, y ese método siempre crea una SFunction.'
    c.da('ZFunction((0,0), 5, (10,1)).minimize(0.5), en x = 0', lambda: Z().minimize(0.5)(0), 0.5, 1e-9, [(0, REVES)])
    c.da('la misma Z cortada, en x = 8', lambda: Z().minimize(0.5)(8), 0.08, 1e-9, [(0.92, REVES), (0.5, REVES)])
    c.curva('la misma Z cortada, en todos los puntos', lambda: Z().minimize(0.5), lambda x: min(z_real(x), 0.5), XS)


@p.capa('Pasa lo mismo con cualquier norma y con cualquier S o Z',
        'El corte con MIN va bien, pero otra operación no. Tiene que aplicarse punto por punto, sea cual sea.', mirar=MIRAR)
def _(c):
    for nombre, forma, real in (('S', S, s_real), ('Z', Z, z_real)):
        for n in ('MIN', 'PROD', 'BDIF', 'EPROD', 'DPROD'):
            c.curva(f'{nombre} activada con {n} al 0.6', lambda: forma().activate(N(n), 0.6), lambda x: N(n)(real(x), 0.6), XS)
        c.curva(f'{nombre}.maximize(0.3)', lambda: forma().maximize(0.3), lambda x: max(real(x), 0.3), XS)
        tri = ((2, 0), (6, 1), (9, 0))
        for que, op, f in (('unión', 'union', max), ('intersección', 'intersect', min)):
            c.curva(f'{que} de {nombre} con un triángulo', lambda: getattr(forma(), op)(fz('Polygon')(*tri)), lambda x: f(real(x), pl(*tri)(x)), XS)
            c.curva(f'{que} de un triángulo con {nombre}', lambda: getattr(fz('Polygon')(*tri), op)(forma()), lambda x: f(real(x), pl(*tri)(x)), XS)
    c.curva('unión de una S y una Z', lambda: S().union(Z()), lambda x: max(s_real(x), z_real(x)), XS)
    r = al_azar(1)
    for _ in range(15):
        a = r.randint(-20, 20); b = a + r.randint(2, 30); w = round(r.uniform(0.05, 0.95), 2)
        c.curva(f'S entre {a} y {b} cortada a {w}', lambda: S(a, b).minimize(w), lambda x: min(s_curva(a, b)(x), w), puntos(a - 3, b + 3))
        c.curva(f'Z entre {a} y {b} cortada a {w}', lambda: Z(a, b).minimize(w), lambda x: min(1 - s_curva(a, b)(x), w), puntos(a - 3, b + 3))


@p.capa('También con el número a la izquierda: 1 - S',
        'Es el mismo fallo en el método de al lado, _operation_, que se usa cuando el número va delante. También devuelve una SFunction.',
        mirar=[('fsets/sfunction.py', 'def _operation_(')])
def _(c):
    dentro = puntos(0, 10, 100)
    for nombre, forma, real in (('S', S, s_real), ('Z', Z, z_real)):
        c.curva(f'1 - {nombre}', lambda: 1 - forma(), lambda x: 1 - real(x), dentro)
        c.curva(f'0.5 / ({nombre} + 1)', lambda: 0.5 / (forma() + 1), lambda x: 0.5 / (real(x) + 1), dentro)
        c.curva(f'{nombre} * 0.5', lambda: forma() * 0.5, lambda x: real(x) * 0.5, dentro)


@p.capa('El área se mide sin pasarse del final',
        'Las curvas ya se cortan bien. Queda la segunda parte: area() avanza sumando el paso una y otra vez, no llega exacto al '
        'final y da un paso de más. Hay que contar los pasos, como hace area_, el método de al lado.',
        mirar=[('fsets/fuzzy_set.py', 'def area('), ('fsets/fuzzy_set.py', 'def area_(')])
def _(c):
    FS = lambda f, a, b: fz('FuzzySet')(f, fz('Interval')(a, b))
    for b in (10, 1, 3.3, 7, 0.7, 25):
        c.da(f'área de un conjunto que vale 1 entre 0 y {b}', lambda: FS(lambda x: 1.0, 0, b).area(), b, b * 1e-6)
    c.da('área de la S cortada a 0.6, entre 0 y 10', lambda: S().minimize(0.6).area(), integral(lambda x: min(s_real(x), 0.6), 0, 10), 2e-3)
    c.da('COG de la S cortada a 0.6', lambda: S().minimize(0.6).COG(), cog(lambda x: min(s_real(x), 0.6), 0, 10), 5e-3)


@p.capa('Un Mamdani con salidas S y Z da el centro real', 'Las piezas van bien por separado, pero el sistema no.',
        mirar=[('variable.py', 'def defuzzify'), *MIRAR])
def _(c):
    casos = (('S', S, s_real, 7.13), ('Z', Z, z_real, 7.13))
    for temp, w in ((33, 0.6), (31, 0.2), (34, 0.8), (38, 1)):
        for act, f in (('MIN', min), ('PROD', lambda y, w: y * w)):
            for nombre, forma, real, viejo in casos:
                c.da(f'salida {nombre}, regla al {w}, activación {act}', lambda: una_salida([forma()], ['temp is hot'], activation=act)(temp),
                     cog(lambda x: f(real(x), w), 0, 10), 5e-3, [
                         (viejo, 'Sale el mismo número que sin cortar la curva.'),
                         (lambda r: r != r, 'Sale el valor por defecto: hay un error escondido (C8).')])
    c.da('dos salidas a la vez: Z al 0.4 y S al 0.6', lambda: una_salida([Z(), S()], ['temp is normal', 'temp is hot'])(33),
         cog(lambda x: max(min(z_real(x), 0.4), min(s_real(x), 0.6)), 0, 10), 5e-3)


p.ejecutar()
