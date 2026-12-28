# A3 · La unión de conjuntos separados no se puede desdifusionar.
# Se ejecuta tal cual: python3 tests/A3.py
from _capas import *

p = Problema('A3', 'La unión de conjuntos separados no se puede desdifusionar', clases=['FuzzySet', 'Interval', 'Gaussian', 'MamdaniSystem'])


def tri(centro, alto=1.0):
    return lambda x: max(0.0, alto * (1 - abs(x - centro)))


def trozo(centro, alto=1.0):
    return fz('FuzzySet')(tri(centro, alto), fz('Interval')(centro - 1, centro + 1))


def unir(*ts):
    u = trozo(*ts[0])
    for t in ts[1:]:
        u = u.union(trozo(*t))
    return u


DOS = ((1,), (9,))
TRAMOS = ("'interval' and 'interval'", 'Esa línea espera dos números, principio y fin. Pero cuando dos conjuntos no se tocan, su intervalo '
          'es una lista de tramos, y al repartirla salen dos tramos en vez de dos números.')
VARIOS = ('unpack', 'Esa línea espera exactamente dos valores, y el intervalo tiene más tramos.')
HUECO = 'Se está recorriendo también el hueco entre los conjuntos, como si fuera un solo intervalo largo. Los 100 pasos se reparten por ' \
        'el hueco y casi ninguno cae donde hay algo. Hay que recorrer cada tramo por separado.'
FS = 'fsets/fuzzy_set.py'


@p.capa('El área y el centro de gravedad', 'area() no sabe recorrer un conjunto partido en tramos.', mirar=[(FS, 'def area('), ('interval.py', 'class Compound')])
def _(c):
    c.da('área de dos triángulos de área 1, en [0,2] y [8,10]', lambda: unir(*DOS).area(), 2, 0.01, [TRAMOS, VARIOS])
    c.da('COG de los mismos', lambda: unir(*DOS).COG(), 5, 0.01, [TRAMOS, VARIOS])
    c.da('COG si el segundo solo llega a 0.5', lambda: unir((1,), (9, 0.5)).COG(), 11 / 3, 0.01, [TRAMOS, VARIOS])
    c.da('COG de Gaussian(0,1) unida con Gaussian(10,1)', lambda: fz('Gaussian')(0, 1).union(fz('Gaussian')(10, 1)).COG(), 5, 0.01, [TRAMOS, VARIOS])


@p.capa('No importa lo grande que sea el hueco', HUECO, mirar=[(FS, 'def area(')])
def _(c):
    for lejos in (30, 1001, 100001):
        c.da(f'área de dos triángulos de área 1, centrados en 1 y en {lejos}', lambda: unir((1,), (lejos,)).area(), 2, 0.01)
        c.da(f'COG de los mismos', lambda: unir((1,), (lejos,)).COG(), (1 + lejos) / 2, lejos * 1e-4)


@p.capa('Los métodos de máximo: LM, RM, CM y MM', 'Alguno de los métodos de máximo sigue sin tratar los tramos.',
        mirar=[(FS, f'def {m}(') for m in ('MM', 'LM', 'RM')])
def _(c):
    PRIMERO = 'Los dos triángulos llegan a 1, así que el último máximo está en 9. O solo se mira el primer tramo, o al avanzar sumando el ' \
              'paso uno sale un poco menor que el otro por redondeo. Contar los pasos lo evita.'
    for m, v in (('LM', 1), ('RM', 9), ('CM', 5), ('MM', 5)):
        c.da(f'{m} de dos triángulos iguales, con máximo en 1 y en 9', lambda: getattr(unir(*DOS), m)(), v, 0.03, [TRAMOS, VARIOS, (1, PRIMERO)])
        c.da(f'{m} si el segundo solo llega a 0.5', lambda: getattr(unir((1,), (9, 0.5)), m)(), 1, 0.03, [
            TRAMOS, (lambda r: r > 1.1, 'El segundo triángulo es más bajo: ahí no está el máximo. Hay que comparar las alturas de todos los tramos.')])
        c.da(f'{m} si el primero solo llega a 0.5', lambda: getattr(unir((1, 0.5), (9,)), m)(), 9, 0.03, [
            TRAMOS, (lambda r: r < 8.9, 'El primer triángulo es más bajo: ahí no está el máximo. Hay que comparar las alturas de todos los tramos.')])


@p.capa('COA: la misma área a cada lado', 'COA solo necesita los extremos del conjunto entero, y Compound ya los da en left y right.', mirar=[(FS, 'def COA(')])
def _(c):
    def reparte(ts):
        def f():
            x = unir(*ts).COA()
            real = lambda t: max(tri(*k)(t) for k in ts)
            izq, der = (sum(integral(lambda t: real(t) if (t <= x) == lado else 0, k[0] - 1, k[0] + 1, 4000) for k in ts) for lado in (True, False))
            if abs(izq - der) > 0.03:
                return f'{x:.4g}, que deja {izq:.3f} a la izquierda y {der:.3f} a la derecha'
        return f
    for ts in (DOS, ((1,), (9, 0.5)), ((1, 0.3), (9,)), ((1, 0.5), (9,), (20, 0.4))):
        c.cumple('COA de triángulos centrados en ' + ', '.join(f'{t[0]} (alto {t[1] if len(t) > 1 else 1})' for t in ts), reparte(ts),
                 'un punto con la misma área a cada lado', [TRAMOS, VARIOS])
    pol = lambda: fz('Polygon')((0, 0), (1, 1), (2, 0)).union(fz('Polygon')((8, 0), (9, 1), (10, 0)))
    c.cumple('COA de dos polígonos separados', lambda: None if 2 - 1e-6 <= (x := pol().COA()) <= 8 + 1e-6 else f'{x}', 'un punto del hueco, entre 2 y 8', [TRAMOS])


@p.capa('coordinates() recorre cada tramo entero', 'Los puntos que devuelve no cubren bien los tramos.', mirar=[(FS, 'def coordinates(')])
def _(c):
    def puntos_mal():
        ps = list(unir(*DOS).coordinates())
        fuera = [x for x, _ in ps if 2 + 1e-9 < x < 8 - 1e-9]
        falsos = [(x, y) for x, y in ps if abs(y - max(tri(1)(x), tri(9)(x))) > 1e-9]
        faltan = [e for e in (0, 2, 8, 10) if not any(abs(x - e) < 1e-6 for x, _ in ps)]
        if falsos:
            return f'el punto {falsos[0]} no es de la curva'
        if faltan:
            return f'no pasa por x = {", ".join(map(str, faltan))}'
        if len(fuera) > 2:
            return f'{len(fuera)} puntos dentro del hueco'
    c.cumple('coordinates() de dos triángulos en [0,2] y [8,10]', puntos_mal, 'puntos de los dos tramos, con sus cuatro extremos', [
        TRAMOS, (lambda r: 'no pasa' in r, 'Cada tramo tiene que incluir su principio y su final.'), (lambda r: 'hueco' in r, HUECO)])


@p.capa('Tres o más tramos, en cualquier orden', 'Con dos tramos va bien y con más no.', mirar=[('interval.py', 'class Compound'), (FS, 'def area(')])
def _(c):
    for orden in ((1, 9, 20), (20, 1, 9), (9, 20, 1)):
        c.da(f'área de triángulos centrados en {orden}', lambda: unir(*[(k,) for k in orden]).area(), 3, 0.01, [TRAMOS, VARIOS])
        c.da(f'COG de los mismos', lambda: unir(*[(k,) for k in orden]).COG(), 10, 0.01, [TRAMOS, VARIOS])
        c.da(f'RM de los mismos', lambda: unir(*[(k,) for k in orden]).RM(), 20, 0.03, [TRAMOS, VARIOS])
    c.da('área de tres triángulos en los que dos se tocan, centrados en 1, 3 y 9', lambda: unir((1,), (3,), (9,)).area(), 3, 0.02)


@p.capa('Como adjetivo de entrada, con una entrada difusa', 'Queda la línea de fuzzify_with, que reparte el intervalo con otro nombre.',
        mirar=[(FS, 'def fuzzify_with('), (FS, 'a, b = interval')])
def _(c):
    entrada = lambda k: fz('FuzzySet')(tri(k), fz('Interval')(k - 1, k + 1))
    grado = lambda k: fz('Adjective')('raro', unir(*DOS)).membership(entrada(k))
    for k, v in ((9, 1), (1, 1), (9.5, 0.75), (5, 0)):
        c.da(f'adjetivo [0,2] ∪ [8,10] y entrada «alrededor de {k}»', lambda: grado(k), v, 0.02, [TRAMOS, VARIOS])


@p.capa('Un Mamdani con salidas separadas', 'Las piezas van bien por separado, pero el sistema no.', mirar=[('variable.py', 'def defuzzify')])
def _(c):
    OCULTO = [(lambda r: r != r, 'Sale el valor por defecto: hay un error escondido (C8).')]
    for temp, w1, w2 in ((33, 0.4, 0.6), (34, 0.2, 0.8), (31, 0.8, 0.2)):
        c.da(f'salidas en [0,2] al {w1} y en [8,10] al {w2}', lambda: una_salida([trozo(1), trozo(9)], ['temp is normal', 'temp is hot'])(temp),
             cog(agregado([(tri(1), w1), (tri(9), w2)]), 0, 10), 0.01, OCULTO)


p.ejecutar()
