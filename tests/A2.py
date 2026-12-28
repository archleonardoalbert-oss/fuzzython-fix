# A2 · Los polígonos dan valores falsos con casi todas las normas.
# Se ejecuta tal cual: python3 tests/A2.py
from _capas import *

p = Problema('A2', 'Los polígonos dan valores falsos con casi todas las normas', clases=['Polygon', 'Triangular', 'Trapezoid', 'MamdaniSystem'])

N = lambda n: fz('get_norm')(n)
NORMAS = {  # escritas aquí aparte, para no comparar la librería consigo misma
    'MIN': min, 'PROD': lambda x, y: x * y, 'BDIF': lambda x, y: max(0, x + y - 1),
    'EPROD': lambda x, y: x * y / (1 + (1 - x) * (1 - y)), 'DPROD': lambda x, y: y if x == 1 else x if y == 1 else 0,
    'MAX': max, 'ASUM': lambda x, y: x + y - x * y, 'BSUM': lambda x, y: min(1, x + y),
    'ESUM': lambda x, y: (x + y) / (1 + x * y), 'NSUM': lambda x, y: (x + y) / max(1, x + y)}
CORTES, UNIONES = ('BDIF', 'EPROD', 'DPROD', 'PROD', 'MIN'), ('BSUM', 'ASUM', 'ESUM', 'NSUM', 'MAX')
TRI, A, B = ((0, 0), (5, 1), (10, 0)), ((0, 0), (4, 1), (8, 0)), ((2, 0), (6, 1), (10, 0))
XS = puntos(0, 10, 500)
P = lambda *ps: fz('Polygon')(*ps)
VERTICES = 'La norma solo se aplica en los vértices, y se unen con rectas. Entre dos vértices la curva real es otra. Un polígono solo ' \
           'sirve si el resultado de verdad está hecho de rectas; si no, hay que ir punto por punto.'
MIRAR = [('fsets/polygon.py', 'def _operation(')]


@p.capa('Activar un polígono con un número', VERTICES, mirar=MIRAR)
def _(c):
    c.da('triángulo (0,0) (5,1) (10,0) activado con BDIF al 0.6, en x = 2', lambda: P(*TRI).activate(N('BDIF'), 0.6)(2), 0, 1e-9, [(0.24, VERTICES)])
    for n in CORTES:
        for w in (0.6, 0.25):
            c.curva(f'el mismo triángulo activado con {n} al {w}', lambda: P(*TRI).activate(N(n), w), lambda x: NORMAS[n](pl(*TRI)(x), w), XS)


@p.capa('Unir y cruzar dos polígonos', VERTICES, mirar=MIRAR)
def _(c):
    for n in UNIONES:
        c.curva(f'unión {n} de dos triángulos', lambda: P(*A).union(P(*B), N(n)), lambda x: NORMAS[n](pl(*A)(x), pl(*B)(x)), XS)
    for n in CORTES:
        if n != 'DPROD':                             # salta en un solo punto: ahí un decimal lo cambia todo
            c.curva(f'intersección {n} de dos triángulos', lambda: P(*A).intersect(P(*B), N(n)), lambda x: NORMAS[n](pl(*A)(x), pl(*B)(x)), XS)
    FS = lambda ps: fz('FuzzySet')(pl(*ps), fz('Interval')(ps[0][0], ps[-1][0]))
    for n in ('BSUM', 'MAX'):
        c.curva(f'unión {n} de un polígono con un conjunto que no lo es', lambda: P(*A).union(FS(B), N(n)), lambda x: NORMAS[n](pl(*A)(x), pl(*B)(x)), XS)
        c.curva(f'unión {n} de un conjunto que no es polígono con uno que sí', lambda: FS(A).union(P(*B), N(n)), lambda x: NORMAS[n](pl(*A)(x), pl(*B)(x)), XS)


@p.capa('También con el número a la izquierda: 0.5 / (P + 1)',
        'Es el mismo fallo en el método de al lado, _operation_, que se usa cuando el número va delante.', mirar=[('fsets/polygon.py', 'def _operation_(')])
def _(c):
    c.curva('1 - triángulo', lambda: 1 - P(*TRI), lambda x: 1 - pl(*TRI)(x), XS)
    c.curva('0.5 / (triángulo + 1)', lambda: 0.5 / (P(*TRI) + 1), lambda x: 0.5 / (pl(*TRI)(x) + 1), XS)
    c.curva('0.5 ** triángulo', lambda: 0.5 ** P(*TRI), lambda x: 0.5 ** pl(*TRI)(x), XS)
    c.curva('triángulo ** 2', lambda: P(*TRI) ** 2, lambda x: pl(*TRI)(x) ** 2, XS)


@p.capa('Lo mismo con Triangular y Trapezoid',
        'Con Polygon va bien y con sus hijas no: Triangular y Trapezoid tienen su propia copia de estos métodos. Si se borran, '
        'heredan la de Polygon.', mirar=[('fsets/triangular.py', 'def _operation('), ('fsets/trapezoid.py', 'def _operation(')])
def _(c):
    TRA = ((0, 0), (3, 1), (6, 1), (10, 0))
    for clase, ps in (('Triangular', TRI), ('Trapezoid', TRA)):
        for n in CORTES:
            c.curva(f'{clase} activado con {n} al 0.6', lambda: fz(clase)(*ps).activate(N(n), 0.6), lambda x: NORMAS[n](pl(*ps)(x), 0.6), XS)
        c.curva(f'0.5 / ({clase} + 1)', lambda: 0.5 / (fz(clase)(*ps) + 1), lambda x: 0.5 / (pl(*ps)(x) + 1), XS)
        for n in UNIONES:
            c.curva(f'unión {n} de {clase} con un polígono', lambda: fz(clase)(*ps).union(P(*B), N(n)), lambda x: NORMAS[n](pl(*ps)(x), pl(*B)(x)), XS)
            c.curva(f'unión {n} de un polígono con {clase}', lambda: P(*B).union(fz(clase)(*ps), N(n)), lambda x: NORMAS[n](pl(*ps)(x), pl(*B)(x)), XS)


@p.capa('Doscientas combinaciones al azar', 'Hay formas en las que el resultado no coincide con aplicar la norma en cada punto.', mirar=MIRAR)
def _(c):
    r = al_azar(2)
    for _ in range(50):
        a, b = poligono_al_azar(r, r.randint(3, 6)), poligono_al_azar(r, r.randint(3, 6))
        fa, fb, w, xs = pl(*a), pl(*b), round(r.uniform(0.05, 0.95), 2), [x + 0.013 for x in puntos(-2, 32, 150)]
        n, m, k = r.choice(CORTES), r.choice(UNIONES), r.choice([n for n in CORTES if n != 'DPROD'])
        c.curva(f'{a} activado con {n} al {w}', lambda: P(*a).activate(N(n), w), lambda x: NORMAS[n](fa(x), w), xs, 1e-7)
        c.curva(f'unión {m} de {a} y {b}', lambda: P(*a).union(P(*b), N(m)), lambda x: NORMAS[m](fa(x), fb(x)), xs, 1e-7)
        c.curva(f'intersección {k} de {a} y {b}', lambda: P(*a).intersect(P(*b), N(k)), lambda x: NORMAS[k](fa(x), fb(x)), xs, 1e-7)
        c.curva(f'corte MIN de {a} al {w}', lambda: P(*a).minimize(w), lambda x: min(fa(x), w), xs, 1e-7)


@p.capa('El área está bien medida', 'A2 en sí ya está. Para que el centro de gravedad salga exacto falta la segunda parte de A1: area() da '
        'un paso de más al final.', mirar=[('fsets/fuzzy_set.py', 'def area(')], falta='A1')
def _(c):
    for b in (10, 40, 3.3):
        c.da(f'área de un conjunto que vale 1 entre 0 y {b}', lambda: fz('FuzzySet')(lambda x: 1.0, fz('Interval')(0, b)).area(), b, b * 1e-6)


@p.capa('Un Mamdani con salidas que no se tocan',
        'Ahora la unión ya no es un polígono, y los conjuntos separados todavía no se saben tratar. Es A3, que va antes que A2.',
        mirar=['interval.py'], falta='A3')
def _(c):
    x, y = ((0, 0), (1, 1), (3, 0)), ((7, 0), (8, 1), (10, 0))
    for act in ('BDIF', 'EPROD', 'PROD'):
        c.da(f'dos triángulos separados, al 0.4 y al 0.6, con activación {act}',
             lambda: una_salida([P(*x), P(*y)], ['temp is normal', 'temp is hot'], activation=act)(33),
             cog(agregado([(pl(*x), 0.4), (pl(*y), 0.6)], NORMAS[act]), 0, 10), 5e-3)


@p.capa('Un Mamdani da el centro real con cada norma', 'Las piezas van bien por separado, pero el sistema no.',
        mirar=[('variable.py', 'def defuzzify'), *MIRAR])
def _(c):
    IGUAL = [(24.4154, 'Sale lo mismo que con PROD: la norma elegida no cambia nada.'),
             (lambda r: r != r, 'Sale el valor por defecto: hay un error escondido (C8).')]
    for act in CORTES:
        c.da(f'sample.py con temp = 33 y activación {act}', lambda: mamdani(activation=act).compute({'temp': 33}),
             cog(agregado([(SHORT, 0.2), (USUAL, 0.4), (LARGE, 0.6)], NORMAS[act]), 0, 40), 0.01, IGUAL if act != 'PROD' else ())
    C = ((1, 0), (7, 1), (9, 0))
    for accu in UNIONES:
        c.da(f'dos triángulos solapados con acumulación {accu}',
             lambda: una_salida([P(*A), P(*C)], ['temp is hot', 'temp is hot'], accumulation=accu)(38),
             cog(agregado([(pl(*A), 1.0), (pl(*C), 1.0)], min, NORMAS[accu]), 0, 9), 0.01, IGUAL[1:])


p.ejecutar()
