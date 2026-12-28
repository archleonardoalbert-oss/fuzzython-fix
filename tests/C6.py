# C6 · Dos bloques con la misma salida se mezclan.
# Se ejecuta tal cual: python3 tests/C6.py
import threading

from _capas import *

p = Problema('C6', 'Dos bloques con la misma salida se mezclan')

MAMDANI = lambda *b: fz('MamdaniSystem')('m', *b)
SOLO_LARGE, SOLO_SHORT = 101 / 3, cog(SHORT, 0, 15)
MEZCLA = 'Cada bloque ve también las fuerzas del otro. Se guardan dentro del adjetivo, que es el mismo para los dos, y se ' \
         'calculan las reglas de todos los bloques antes de sacar el primer resultado.'
MIRAR = [('systems/mamdani.py', 'def inference'), ('systems/mamdani.py', 'def defuzzify'), ('adjective.py', 'def set_strength')]


def dos(s=None, regla1='if temp is hot then tm is large', regla2='if temp is hot then tm is short', **kw):
    s = s or escenario()
    return MAMDANI(bloque([regla1], s, nombre='b1', **kw), bloque([regla2], s, nombre='b2'))


@p.capa('Un bloque solo calcula bien', 'Falla incluso con un único bloque, así que se ha roto el cálculo normal.', mirar=MIRAR)
def _(c):
    c.da('un bloque con «hot -> large», temp = 38', lambda: mamdani(['if temp is hot then tm is large']).compute({'temp': 38}), SOLO_LARGE, 1e-3)
    c.da('un bloque con «hot -> short», temp = 38', lambda: mamdani(['if temp is hot then tm is short']).compute({'temp': 38}), SOLO_SHORT, 1e-3)
    dos_reglas = ['if temp is hot then tm is large with 0.3', 'if temp is hot then tm is large', 'if temp is hot then tm is large with 0.5']
    c.da('tres reglas sobre el mismo adjetivo, con pesos 0.3, 1 y 0.5', lambda: mamdani(dos_reglas).compute({'temp': 38}), SOLO_LARGE, 1e-3, [
        (lambda r: True, 'Si varias reglas dan fuerza al mismo adjetivo, tiene que quedarse la mayor. Ahora se queda otra, '
                         'seguramente la última.')])


@p.capa('Dos bloques no se mezclan', MEZCLA, mirar=MIRAR)
def _(c):
    pistas = [(20.0, MEZCLA)]
    for b, v in (('b1', SOLO_LARGE), ('b2', SOLO_SHORT)):
        c.da(f'b1 = hot -> large y b2 = hot -> short: resultado de {b}', lambda: dos().compute({'temp': 38})[b], v, 1e-3, pistas)


@p.capa('Tampoco si comparten el mismo adjetivo, ni al repetir el cálculo',
        'Queda algo guardado de un bloque para otro, o de un cálculo para el siguiente.', mirar=MIRAR)
def _(c):
    for orden in ((1, 0.3), (0.3, 1)):
        for b, w in zip(('b1', 'b2'), orden):
            c.da(f'los dos bloques sobre large, con pesos {orden[0]} y {orden[1]}: resultado de {b}',
                 lambda: dos(regla1=f'if temp is hot then tm is large with {orden[0]}',
                             regla2=f'if temp is hot then tm is large with {orden[1]}').compute({'temp': 38})[b],
                 cog(lambda x: min(LARGE(x), w), 25, 40), 1e-3, [
                     (lambda r: True, 'Un bloque usa la fuerza que el otro dejó en el mismo adjetivo. Antes de cada bloque hay '
                                      'que empezar de cero.')])
    s = escenario()
    m = dos(s, regla2='if temp is cold then tm is short')
    for temp, b, v in ((38, 'b1', SOLO_LARGE), (5, 'b2', SOLO_SHORT), (38, 'b1', SOLO_LARGE), (38, 'b2', 0), (5, 'b1', 0)):
        c.da(f'el mismo sistema, usado seguido con temp = {temp}: resultado de {b}', lambda: m.compute({'temp': temp})[b], v, 1e-3, [
            (lambda r: True, 'Quedan fuerzas del cálculo anterior.')])
    c.da('bloque b1 con activación PROD y b2 con MIN, temp = 33: resultado de b1',
         lambda: dos(activation='PROD').compute({'temp': 33})['b1'], SOLO_LARGE, 1e-3)
    c.da('pedir solo la variable tm, compute(entradas, salidas): resultado de b2',
         lambda: (lambda s: dos(s).compute({'temp': 38}, {'tm': s['tm']})['b2'])(escenario()), SOLO_SHORT, 1e-3)


@p.capa('Veinte sistemas al azar, con hasta cuatro bloques', 'Con más bloques o más reglas, alguno ve lo que no es suyo.', mirar=MIRAR)
def _(c):
    r = al_azar(6)
    F_IN, F_OUT = dict(cold=COLD, normal=NORMAL, hot=HOT), dict(short=SHORT, usual=USUAL, large=LARGE)
    for i in range(20):
        temp = r.choice([3, 17, 19, 25, 31, 33, 34, 38])
        reglas = {f'b{k}': [(r.choice(list(F_IN)), r.choice(list(F_OUT)), r.choice([1, 0.5, 0.3])) for _ in range(r.randint(1, 3))]
                  for k in range(r.randint(2, 4))}
        s = escenario()
        m = MAMDANI(*[bloque([f'if temp is {e} then tm is {o} with {w}' for e, o, w in rs], s, nombre=b) for b, rs in reglas.items()])
        for b, rs in reglas.items():
            fuerzas = [(F_OUT[o], w * F_IN[e](temp)) for e, o, w in rs]
            v = cog(agregado(fuerzas), 0, 40, 4000) if any(f for _, f in fuerzas) else 0
            c.da(f'sistema {i + 1}, temp = {temp}, bloque {b} de {len(reglas)}', lambda: m.compute({'temp': temp})[b], v, 2e-3)


HILOS = 'Los bloques ya no se mezclan: el arreglo corto está bien. Falta el completo. Si dos hilos calculan a la vez, uno pisa ' \
        'los datos del otro, porque compute() todavía guarda algo en objetos compartidos (adjetivos o variables).'


@p.capa('Dos cálculos a la vez no se pisan', HILOS, mirar=[
        ('adjective.py', 'self._strength = value'), ('ruleblock.py', '.value = value'), ('predicate.py', 'self.variable.value')])
def _(c):
    def cruzado(zona):
        """Para el cálculo de temp = 38 justo a la mitad, hace otro entero con temp = 5, y lo deja seguir."""
        s = escenario()
        medio, otro = threading.Event(), threading.Event()

        def lenta(f):
            def g(x):
                if threading.current_thread().name == 'A' and not medio.is_set():
                    medio.set()
                    otro.wait(1.5)
                return f(x)
            return g
        FS, I, Ad = fz('FuzzySet'), fz('Interval'), fz('Adjective')
        if zona == 'entrada':
            s['pausa'] = Ad('pausa', FS(lenta(lambda x: 1.0), I(0, 40)))
            s['temp'] = var('temp', s['pausa'], s['cold'], s['normal'], s['hot'])
            reglas = ['if temp is pausa and temp is hot then tm is large']
        else:
            s['large'] = Ad('large', FS(lenta(LARGE), I(25, 40)))
            s['tm'] = var('tm', s['short'], s['usual'], s['large'], defuzzification='COG', default=0)
            reglas = ['if temp is hot then tm is large']
        a = MAMDANI(bloque([*reglas, 'if temp is cold then tm is short'], s))
        salida = {}

        def correr(nombre, temp):
            try:
                salida[nombre] = numero(a.compute({'temp': temp}))
            except Exception as e:
                salida[nombre] = e
        ha = threading.Thread(target=correr, args=('A', 38), name='A')
        ha.start(); medio.wait(3)
        hb = threading.Thread(target=correr, args=('B', 5), name='B')
        hb.start(); hb.join(1); otro.set(); ha.join(8); hb.join(8)
        for n, v in (('A', SOLO_LARGE), ('B', SOLO_SHORT)):
            if isinstance(salida.get(n), Exception):
                raise salida[n]
            if n not in salida or abs(salida[n] - v) > 0.2:
                return f'el de temp = {38 if n == "A" else 5} da {salida.get(n)}, y debería dar {v:.4g}'
    for zona in ('entrada', 'salida'):
        c.cumple(f'calcular con temp = 5 en mitad de un cálculo con temp = 38 (mientras mira el conjunto de {zona})',
                 lambda: cruzado(zona), 'cada uno su resultado: 33.67 y 6.333', t=30, pistas=[
                     (str, HILOS + (' En este caso, el valor de entrada.' if zona == 'entrada' else ' En este caso, las fuerzas.'))])

    def carrera(crear, casos):
        malos, cambio = [], sys.getswitchinterval()
        compartido = crear()

        def trabajar(temp, v):
            for _ in range(150):
                try:
                    x = numero(compartido.compute({'temp': temp}))
                    if abs(x - v) > 1e-3:
                        malos.append(x)
                except Exception as e:
                    malos.append(e)
        sys.setswitchinterval(1e-6)
        try:
            hilos = [threading.Thread(target=trabajar, args=cv) for cv in casos * 2]
            [h.start() for h in hilos]; [h.join() for h in hilos]
        finally:
            sys.setswitchinterval(cambio)
        if malos:
            return f'{len(malos)} resultados malos de {300 * len(casos)}, por ejemplo {malos[0]!r}'
    c.cumple('cuatro hilos usando el mismo sistema Mamdani', lambda: carrera(
        lambda: mamdani(['if temp is hot then tm is large', 'if temp is cold then tm is short']),
        [(38, SOLO_LARGE), (5, SOLO_SHORT)]), 'todos bien', t=60)
    c.cumple('cuatro hilos usando el mismo sistema Sugeno', lambda: carrera(
        lambda: sugeno(['if temp is hot then z = temp*2 + 1', 'if temp is cold then z = temp*3']), [(38, 77), (5, 15)]), 'todos bien', t=60,
        pistas=[(str, HILOS + ' En Mamdani ya va bien; falta Sugeno.')])
    c.cumple('cuatro hilos usando el mismo sistema Tsukamoto', lambda: carrera(
        lambda: tsukamoto(['t:if temp is hot then tm is large', 't:if temp is cold then tm is short']), [(38, 40), (5, 0)]), 'todos bien', t=60,
        pistas=[(str, HILOS + ' En Mamdani y Sugeno ya va bien; falta Tsukamoto.')])


p.ejecutar()
