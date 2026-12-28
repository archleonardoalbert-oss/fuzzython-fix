# A10 · Una entrada difusa puede dejar el programa colgado.
# Se ejecuta tal cual: python3 tests/A10.py
from _capas import *

p = Problema('A10', 'Una entrada difusa puede dejar el programa colgado', clases=['FuzzySet', 'Interval', 'Gaussian', 'Triangular', 'Adjective', 'MamdaniSystem'])

FS = lambda f, a, b: fz('FuzzySet')(f, fz('Interval')(a, b))
grado = lambda adjetivo, entrada: fz('Adjective')('a', adjetivo).membership(entrada)
MIRAR = [('fsets/fuzzy_set.py', 'def fuzzify_with('), ('fsets/fuzzy_set.py', 'while a <= b'), ('fsets/fuzzy_set.py', 'a += step')]
UN_PUNTO = 'El método avanza sumando el paso. Si la zona común es un solo punto, el paso es 0 y nunca llega al final. El número de vueltas tiene ' \
           'que estar fijado de antemano.'
ESTRECHA = 'El paso 0 ya se trata aparte, pero una zona estrechísima da un paso tan pequeño que al sumarlo no cambia nada. Contar los pasos ' \
           'resuelve los dos casos.'


@p.capa('Si solo se tocan en un punto, termina', UN_PUNTO, mirar=MIRAR)
def _(c):
    c.da('adjetivo x en [0,1] y entrada 2-x en [1,2], que se tocan en 1', lambda: grado(FS(lambda x: x, 0, 1), FS(lambda x: 2 - x, 1, 2)), 1, 1e-9, t=2, pistas=[
        (Colgado, UN_PUNTO), (ZeroDivisionError, 'Se divide entre el paso, que en este caso es 0.'),
        (0, 'Ya no se cuelga, pero ese único punto no se mira. Es el único que hay, y su valor es el resultado.')])
    c.da('Gaussian(0,1) y Triangular((1,0), (2,1), (3,0))', lambda: grado(fz('Gaussian')(0, 1), fz('Triangular')((1, 0), (2, 1), (3, 0))), 0, 1e-9, t=2)
    for forma, que in ((lambda: FS(lambda x: x / 10, 0, 10), 'un conjunto cualquiera'), (lambda: fz('Polygon')((0, 0), (10, 1)), 'un polígono')):
        c.da(f'entrada con intervalo [3, 3] sobre {que} que vale x/10', lambda: grado(forma(), FS(lambda x: 1.0, 3, 3)), 0.3, 1e-9, t=2)


@p.capa('Si la zona común es muy estrecha, también', ESTRECHA, mirar=MIRAR)
def _(c):
    for a in (1.0, 1000.0, 1e9):
        b = math.nextafter(a, math.inf)
        c.da(f'zona común entre {a:g} y el número siguiente', lambda: grado(FS(lambda x: 0.7, a - 1, b), FS(lambda x: 1.0, a, a + 1)), 0.7, 1e-9, [(Colgado, ESTRECHA)], t=2)
    c.da('zona común de una billonésima, en 1000', lambda: grado(FS(lambda x: 0.7, 0, 1000 + 1e-12), FS(lambda x: 1.0, 1000, 1001)), 0.7, 1e-9, t=2)


@p.capa('Se miran los dos extremos de la zona',
        'El recorrido se deja el primer punto o el último. Con 100 pasos hay 101 puntos.', mirar=MIRAR)
def _(c):
    for a, b in ((0, 1), (0, 10), (2, 3.7), (-5, 0.3), (0, 0.7)):
        sube, uno = (lambda x: (x - a) / (b - a)), (lambda x: 1.0)
        c.da(f'adjetivo que sube hasta 1 en {b}, último punto de la zona', lambda: grado(FS(sube, a, b), FS(uno, a, b)), 1, 1e-9, t=2)
        c.da(f'adjetivo que baja desde 1 en {a}, primer punto de la zona', lambda: grado(FS(lambda x: 1 - sube(x), a, b), FS(uno, a, b)), 1, 1e-9, t=2)


@p.capa('Cuarenta entradas al azar dan el grado correcto', 'Termina, pero el grado no es el mayor valor de la zona común.', mirar=MIRAR)
def _(c):
    r = al_azar(10)
    for _ in range(40):
        a1, l1, a2, l2 = r.randint(0, 20), r.randint(2, 15), r.randint(0, 20), r.randint(2, 15)
        f = pl((a1, 0), (a1 + l1 / 2, 1), (a1 + l1, 0)); g = pl((a2, 0), (a2 + l2 / 2, 1), (a2 + l2, 0))
        ini, fin = max(a1, a2), min(a1 + l1, a2 + l2)
        v = max(min(f(x), g(x)) for x in puntos(ini, fin, 4000)) if ini <= fin else 0
        c.da(f'triángulos en [{a1}, {a1 + l1}] y [{a2}, {a2 + l2}]', lambda: grado(FS(f, a1, a1 + l1), FS(g, a2, a2 + l2)), v, 0.03, t=2)


@p.capa('Un sistema completo con entradas difusas', 'El grado va bien por separado, pero el sistema no.', mirar=MIRAR)
def _(c):
    def sistema(centro, ancho):
        s = escenario()
        s['templado'] = fz('Adjective')('templado', FS(pl((20, 0), (25, 1), (30, 0)), 20, 30))
        s['caliente'] = fz('Adjective')('caliente', FS(HOT, 30, 40))
        s['temp'] = var('temp', s['templado'], s['caliente'])
        m = mamdani(['if temp is templado then tm is short', 'if temp is caliente then tm is large'], s)
        return m.compute({'temp': FS(pl((centro - ancho, 0), (centro, 1), (centro + ancho, 0)), centro - ancho, centro + ancho)})
    c.da('entrada entre 30 y 34, que toca «templado» solo en 30', lambda: sistema(32, 2), cog(lambda x: min(LARGE(x), 4 / 7), 25, 40), 0.02, t=3)
    c.da('entrada entre 16 y 20, que toca «templado» solo en 20: sale el default', lambda: sistema(18, 2), 0, 1e-9, t=3)
    c.da('entrada entre 38 y 42, que «caliente» alcanza entero', lambda: sistema(38, 2), 101 / 3, 1e-2, t=3)


p.ejecutar()
