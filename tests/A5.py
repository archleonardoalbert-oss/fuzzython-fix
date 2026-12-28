# A5 · PiFunction falla al evaluarla.
# Se ejecuta tal cual: python3 tests/A5.py
from _capas import *

p = Problema('A5', 'PiFunction falla al evaluarla', clases=['PiFunction', 'MamdaniSystem'])

Pi = lambda *a, **k: fz('PiFunction')(*a, **k)
MIRAR = [('fsets/pifunction.py', 'def __call__'), ('fsets/pifunction.py', 'def __init__')]


def real(centro, delta, bajo=0, alto=1):
    s = s_curva(centro - delta, centro)
    return lambda x: bajo + (alto - bajo) * s(centro - abs(x - centro))


@p.capa('Se puede evaluar', 'PiFunction construye mal las dos mitades de la campana.', mirar=MIRAR)
def _(c):
    PUNTO = [('not subscriptable', 'SFunction y ZFunction esperan que el principio y el final sean puntos (x, altura), y se les está pasando solo '
                                   'el número.')]
    for x, v in ((5, 1), (3, 0), (4, 0.5), (3.5, 0.125)):
        c.da(f'PiFunction(5, 2) en x = {x}', lambda: Pi(5, 2)(x), v, 1e-9, PUNTO)


@p.capa('Baja por la derecha igual que sube por la izquierda',
        'La mitad izquierda va bien y la derecha no.', mirar=MIRAR[:1])
def _(c):
    REVES = 'La mitad derecha está del revés. Si se usa ZFunction, sus alturas van al contrario de lo que parece: 0 en el principio y 1 en el ' \
            'final. Con el reflejo respecto al centro no hace falta.'
    for x, v in ((6, 0.5), (6.5, 0.125), (7, 0), (5.5, 0.875)):
        c.da(f'PiFunction(5, 2) en x = {x}', lambda: Pi(5, 2)(x), v, 1e-9, [(1 - v, REVES)] if v != 0.5 else ())
    for x in (-10, 2.9, 7.1, 20):
        c.da(f'PiFunction(5, 2) en x = {x}, fuera de la campana', lambda: Pi(5, 2)(x), 0, 1e-12, [(1, REVES)])


@p.capa('Respeta la altura mínima y la máxima',
        'min_ y max_ no se usan, o se usan solo en los extremos.', mirar=[('fsets/pifunction.py', '_min_ ='), *MIRAR[:1]])
def _(c):
    MEDIO = 'min_ y max_ se han pasado como alturas de los puntos de la S. Eso no sirve: dentro de la curva SFunction va siempre de 0 a 1. Hay ' \
            'que estirar el resultado después.'
    for x, v, viejo in ((5, 0.8, 1), (3, 0.2, 0), (0, 0.2, 0), (7, 0.2, 0), (4, 0.5, None), (3.5, 0.275, 0.125), (6.5, 0.275, 0.125), (4.5, 0.725, 0.875)):
        c.da(f'PiFunction(5, 2, min_=0.2, max_=0.8) en x = {x}', lambda: Pi(5, 2, min_=0.2, max_=0.8)(x), v, 1e-9,
             [(viejo, MEDIO if x in (3.5, 6.5, 4.5) else 'min_ y max_ se guardan, pero no se usan.')] if viejo is not None else ())


@p.capa('Treinta campanas al azar', 'Con otros centros o anchuras no sale la curva correcta.', mirar=MIRAR)
def _(c):
    r = al_azar(5)
    for _ in range(30):
        k, d = r.randint(-20, 20) + r.choice([0, 0.5]), r.choice([0.5, 1, 3, 7, 12.5])
        bajo, alto = r.choice([(0, 1), (0, 1), (0.1, 0.9), (0, 0.6), (0.3, 1)])
        c.curva(f'PiFunction({k}, {d}, {bajo}, {alto})', lambda: Pi(k, d, bajo, alto), real(k, d, bajo, alto), puntos(k - 2 * d, k + 2 * d))

    def varias():
        a, b = Pi(5, 2), Pi(20, 4, 0.1, 0.7)
        if abs(a(4) - 0.5) > 1e-9 or abs(b(18) - 0.4) > 1e-9:
            return f'la primera da {a(4):.3g} en 4 y la segunda {b(18):.3g} en 18'
    c.cumple('crear dos campanas distintas y evaluar las dos', varias, '0.5 y 0.4', [
        (str, 'Las dos campanas comparten datos. Lo que se guarda en __init__ tiene que ser de cada objeto (self), no de la clase.')])


@p.capa('membership coincide', 'A5 en sí ya está. membership sigue dando el valor de FuzzySet, que es A4 y va antes.',
        mirar=[('fsets/fuzzy_set.py', 'membership = __call__')], falta='A4')
def _(c):
    for x in (3, 4, 5, 6.5):
        c.da(f'PiFunction(5, 2).membership({x})', lambda: Pi(5, 2).membership(x), real(5, 2)(x), 1e-9)


@p.capa('Dentro de un sistema, de entrada y de salida', 'La campana suelta va bien, pero en un sistema no.', mirar=MIRAR)
def _(c):
    c.da('COG de PiFunction(5, 2)', lambda: Pi(5, 2).COG(), 5, 1e-3)

    def entrada(temp):
        s = escenario()
        s['templado'] = fz('Adjective')('templado', Pi(25, 10))
        s['temp'] = var('temp', s['templado'])
        return mamdani(['if temp is templado then tm is large'], s).compute({'temp': temp})
    for temp, w in ((25, 1), (20, 0.5), (32.5, 0.125)):
        c.da(f'como entrada: «templado» con temp = {temp}', lambda: entrada(temp), cog(lambda x: min(LARGE(x), w), 25, 40), 1e-3)
    c.da('como entrada, con el conjunto Singleton(20)', lambda: entrada(fz('Singleton')(20)), cog(lambda x: min(LARGE(x), 0.5), 25, 40), 1e-3)
    for temp, w in ((38, 1), (33, 0.6)):
        c.da(f'como salida, con la regla al {w}, junto a un triángulo', lambda: una_salida(
            [Pi(5, 2), fz('Polygon')((6, 0), (8, 1), (10, 0))], ['temp is hot', 'temp is hot'])(temp),
            cog(agregado([(real(5, 2), w), (pl((6, 0), (8, 1), (10, 0)), w)]), 3, 10), 0.03, [
                (lambda r: r != r, 'Sale el valor por defecto: hay un error escondido (C8).')])


p.ejecutar()
