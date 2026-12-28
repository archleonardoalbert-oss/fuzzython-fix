# C5 · Los trapecios no se pueden desdifusionar, y su atajo es falso.
# Se ejecuta tal cual: python3 tests/C5.py
from _capas import *

p = Problema('C5', 'Los trapecios no se pueden desdifusionar, y su atajo es falso', clases=['Trapezoid', 'Polygon'])

T = lambda *ps: fz('Trapezoid')(*ps)
MIRAR = [('fsets/trapezoid.py', f'def {m}(') for m in ('COG', 'COA', 'CM', 'MM')]
ATAJO = 'Ya no falla, pero sigue usando el punto medio de la parte plana. Eso solo vale si los dos lados son iguales.'


def bisectriz(f, a, b, n=20000):
    """La x que deja la misma área a cada lado."""
    h, total, suma = (b - a) / n, integral(f, a, b, n), 0
    for i in range(n):
        suma += (f(a + i * h) + f(a + (i + 1) * h)) / 2 * h
        if suma >= total / 2:
            return a + (i + 1) * h


@p.capa('Con un trapecio simétrico no hay error',
        'Un método de Trapezoid falla en vez de dar un número.', mirar=MIRAR)
def _(c):
    for m in ('COG', 'COA', 'CM', 'MM'):
        c.da(f'{m} del trapecio (0,0) (1,1) (2,1) (3,0)', lambda: getattr(T((0, 0), (1, 1), (2, 1), (3, 0)), m)(), 1.5, 1e-3, [
            ("'int' object is not iterable", 'sum() espera una lista y recibe un número, porque b[0]+c[0] ya es la suma. Pero '
             'quitar el sum no basta: mira la guía antes, que la fórmula también es falsa.'),
            ("'float' object is not iterable", 'sum() espera una lista y recibe un número, porque b[0]+c[0] ya es la suma.')])


@p.capa('Con un lado más largo, el centro se mueve hacia él', ATAJO, mirar=MIRAR[:2])
def _(c):
    A = ((0, 0), (1, 1), (2, 1), (5, 0))
    c.da('COG del trapecio (0,0) (1,1) (2,1) (5,0)', lambda: T(*A).COG(), 19 / 9, 1e-6, [(1.5, ATAJO)])
    c.da('COA del mismo trapecio', lambda: T(*A).COA(), 2.0, 1e-4, [(1.5, ATAJO)])
    c.da('COG de su espejo (0,0) (3,1) (4,1) (5,0)', lambda: T((0, 0), (3, 1), (4, 1), (5, 0)).COG(), 5 - 19 / 9, 1e-6, [(3.5, ATAJO)])
    for m, v in (('LM', 1), ('RM', 2), ('CM', 1.5), ('MM', 1.5)):
        c.da(f'{m} del trapecio (0,0) (1,1) (2,1) (5,0)', lambda: getattr(T(*A), m)(), v, 0.05)


@p.capa('Con la parte plana abajo, los máximos están en los extremos',
        'CM o MM siguen con el atajo del punto medio: en un trapecio en U eso es el valle, donde la pertenencia es mínima.',
        mirar=MIRAR[2:])
def _(c):
    U = ((0, 1), (1, 0), (2, 0), (5, 1))
    for m, v in (('CM', 2.5), ('MM', 2.5), ('LM', 0), ('RM', 5)):
        c.da(f'{m} del trapecio en U (0,1) (1,0) (2,0) (5,1)', lambda: getattr(T(*U), m)(), v, 0.06)
    c.da('COG del mismo trapecio en U', lambda: T(*U).COG(), cog(pl(*U), 0, 5), 1e-4)


@p.capa('Sesenta trapecios al azar coinciden con el cálculo directo',
        'Hay formas de trapecio en las que el centro sigue sin ser el real.', mirar=MIRAR[:2])
def _(c):
    r = al_azar(5)
    for i in range(60):
        ps = list(poligono_al_azar(r))
        if i % 2:                                    # la mitad, con la parte de arriba plana
            ps[2] = (ps[2][0], ps[1][1])
        if max(y for _, y in ps) == 0:
            continue
        ps, a, b = tuple(ps), ps[0][0], ps[-1][0]
        c.da(f'COG de {ps}', lambda: T(*ps).COG(), cog(pl(*ps), a, b, 3000), 2e-3)
        c.da(f'COA de {ps}', lambda: T(*ps).COA(), bisectriz(pl(*ps), a, b, 3000), 2e-2)


@p.capa('Dentro de un Mamdani sale el centro real',
        'El trapecio suelto va bien, pero dentro de un sistema no.', mirar=[('variable.py', 'def defuzzify')])
def _(c):
    OCULTO = [(lambda r: r != r, 'Sale el valor por defecto: el trapecio todavía da un error y Variable lo esconde (C8).'), (1.5, ATAJO)]
    for act in ('PROD', 'MIN'):
        for ps in (((10, 0), (15, 1), (25, 1), (30, 0)), ((0, 0), (1, 1), (2, 1), (5, 0))):
            c.da(f'salida {ps} con activación {act}', lambda: una_salida([T(*ps)], ['temp is hot'], activation=act)(38),
                 cog(pl(*ps), ps[0][0], ps[-1][0]), 1e-4, OCULTO)
    ps = ((0, 0), (1, 1), (2, 1), (5, 0))
    c.da(f'salida {ps} con PROD y la regla al 0.6', lambda: una_salida([T(*ps)], ['temp is hot'], activation='PROD')(33), 19 / 9, 1e-4, OCULTO)


p.ejecutar()
