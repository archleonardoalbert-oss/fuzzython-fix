# A13 · ALTO · COA entra en bucle infinito
#
# Qué pasa: fsets/fuzzy_set.py:164-190 (COA) y 368-384 (area_). COA divide el intervalo por la mitad
# hasta que las áreas de los dos lados se diferencian en menos de 1e-7. Las áreas son aproximadas, así
# que a veces esa diferencia no se alcanza nunca: con Gaussian(10,2) recortada a 0.7 se queda en 0.0025.
# El intervalo sigue encogiendo hasta que el paso de area_ es tan pequeño que `a += step` no cambia
# `a`, y su `while a < b` no termina. Ejecutado: un Mamdani con salida Gaussian(10,2) y COA se cuelga
# cuando la regla dispara con 0.65, 0.7 o 0.8.
#
# Solucionado cuando: COA y area_ terminan siempre, y COA da el punto que parte el área en dos.
from _comun import *

inicio('A13', 'Alto', 'COA: bucle infinito')

FS = lambda f, a, b: fz('FuzzySet')(f, fz('Interval')(a, b))
campana = lambda c, s: lambda x: math.exp(-(x - c) ** 2 / (2 * s * s))


def mitad(f, a, b, n=100000):
    """Punto que parte en dos el área de f, calculado sin fuzzython."""
    h = (b - a) / n
    ys = [f(a + i * h) for i in range(n + 1)]
    trozos = [(y1 + y2) * h / 2 for y1, y2 in zip(ys, ys[1:])]
    falta = sum(trozos) / 2
    for i, t in enumerate(trozos):
        if t >= falta:
            return a + (i + falta / t) * h
        falta -= t


@prueba('Gaussian(10,2) recortada a 0.65, 0.7 y 0.8: el COA es el centro, 10', t=4)
def _():
    for w in (0.65, 0.7, 0.8):
        cerca(fz('Gaussian')(10, 2).minimize(w).COA(), 10, 1e-6, f'COA con {w}')

@prueba('Mamdani con salida gaussiana y COA: da 10 con cualquier fuerza', t=4)
def _():
    A = fz('Adjective')
    med, hot = A('med', fz('Gaussian')(10, 2)), A('hot', fz('Polygon')((0, 0), (10, 1)))
    s = dict(med=med, hot=hot, t=var('t', hot), y=var('y', med, defuzzification='COA', default=0))
    m = mamdani(['if t is hot then y is med'], s)
    for t in (1, 3, 5, 6.5, 7, 8, 9, 10):
        cerca(numero(m.compute({'t': t})), 10, 1e-6, f'salida con t = {t}')

@prueba('Curva S recortada a 0.7 (asimétrica): coincide con el cálculo independiente', t=4)
def _():
    f = lambda x: min(0.7, s_curva(0, 10)(x))
    return cerca(FS(f, 0, 10).COA(), mitad(f, 0, 10), 1e-3, 'COA')

@prueba('Unión de dos gaussianas recortadas: coincide con el cálculo independiente', t=4)
def _():
    G = fz('Gaussian')
    f = lambda x: max(min(0.8, campana(0, 2)(x)), min(0.3, campana(3, 2)(x)))
    u = G(0, 2).minimize(0.8).union(G(3, 2).minimize(0.3))
    return cerca(u.COA(), mitad(f, -2, 5), 1e-3, 'COA')

@prueba('COA(precision=0) termina y da el mismo punto', t=4)
def _():
    return cerca(FS(lambda x: x, 0, 1).COA(precision=0), math.sqrt(0.5), 1e-4, 'COA')

@prueba('area_ termina en un intervalo más estrecho que lo que distingue un float', t=4)
def _():
    return cerca(FS(lambda x: 1.0, 0, 20).area_(10, 10 + 2e-15), 0, 1e-12, 'área')

@prueba('Control: el COA de Polygon((0,0),(3,1),(10,0)) sigue siendo exacto')
def _():
    return cerca(fz('Polygon')((0, 0), (3, 1), (10, 0)).COA(), 10 - math.sqrt(35), 1e-6, 'COA')

fin()
