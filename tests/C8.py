# C8 · Los errores al desdifusionar quedan ocultos.
# Se ejecuta tal cual: python3 tests/C8.py
from _capas import *

p = Problema('C8', 'Los errores al desdifusionar quedan ocultos')

MIRAR = [('variable.py', 'def defuzzify')]


def con_salida(**kw):
    s = escenario()
    s['tm'] = var('tm', s['short'], s['usual'], s['large'], **kw)
    return s


def singletons(default=-1, *xs):
    return una_salida([fz('Singleton')(x) for x in xs], ['temp is hot', 'temp is normal'][:len(xs)], 'COGS', default)


ESCONDE = [(lambda r: numero(r) in (-1, None, -7), 'Sale el valor por defecto: el error se sigue atrapando dentro de defuzzify.')]


@p.capa('Si ninguna regla se cumple, sale el valor por defecto',
        'Que no se cumpla ninguna regla es normal, no un error. Hay que comprobarlo antes de calcular y devolver default.',
        mirar=[*MIRAR, ('variable.py', 'disjunction(')])
def _(c):
    VACIO = [('reduce() of empty', 'Se intentan unir cero conjuntos. Al quitar el try hay que tratar antes el caso normal: si '
                                   'ninguna regla se cumple, devolver default.'),
             ('empty', 'Se intentan unir cero conjuntos. Si ninguna regla se cumple, hay que devolver default antes de calcular.'),
             (ZeroDivisionError, 'Es el segundo sitio del caso «ninguna regla»: en COGS la suma de fuerzas es 0 y se divide '
                                 'entre ella.')]
    for m in ('COG', 'COA', 'LM', 'MM'):
        c.da(f'método {m}, default = -7, sin reglas que se cumplan', lambda: mamdani(
            ['if temp is hot then tm is large'], con_salida(defuzzification=m, default=-7)).compute({'temp': 5}), -7, 0, VACIO)
    c.da('método COGS, default = -7, sin reglas que se cumplan', lambda: singletons(-7, 10)(5), -7, 0, VACIO)

    def ninguno():
        r = numero(mamdani(['if temp is hot then tm is large'], con_salida(defuzzification='COG')).compute({'temp': 5}))
        if r is not None:
            return repr(r)
    c.cumple('lo mismo sin haber puesto default', ninguno, 'None', VACIO)


@p.capa('Un error de verdad llega a quien llamó',
        'Algo falla al calcular la salida y nadie se entera.', mirar=[('variable.py', 'except')])
def _(c):
    for m in ('CGO', 'NOEXISTE'):
        c.rechaza(f'un método mal escrito, {m!r}', lambda: mamdani(s=con_salida(defuzzification=m, default=-1)).compute({'temp': 33}), m, ESCONDE)

    def roto(fallo):
        def f(x):
            raise fallo
        return fz('FuzzySet')(f, fz('Interval')(0, 10))
    for fallo in (ValueError('boom'), TypeError('boom'), ZeroDivisionError('boom'), AttributeError('boom')):
        parcial = [(lambda r: True, 'El método mal escrito ya da un error, pero este otro se sigue atrapando. Dejar pasar solo '
                                    'algunos tipos de error esconde el resto.')]
        c.rechaza(f'un conjunto de salida que lanza {type(fallo).__name__}: boom',
                  lambda: una_salida([roto(fallo)], ['temp is hot'], default=-1)(38), 'boom', ESCONDE if c.fallos else parcial)
    c.rechaza('una salida sin método (defuzzification=None)',
              lambda: mamdani(s=con_salida(defuzzification=None, default=-1)).compute({'temp': 33}), (), ESCONDE)


@p.capa('No se imprime el mensaje interno',
        'El resultado es correcto, pero se sigue escribiendo en pantalla un mensaje interno de Python.', mirar=[('variable.py', 'print(')])
def _(c):
    def callado(f):
        _, out, err = capturar(f)
        texto = '\n'.join(l for l in (out + err).splitlines() if 'time' not in l.lower()).strip()
        if texto:
            return f'imprime: {texto[:150]}'
    c.cumple('COG sin reglas que se cumplan', lambda: callado(lambda: mamdani(
        ['if temp is hot then tm is large'], con_salida(defuzzification='COG', default=-1)).compute({'temp': 5})), 'nada en pantalla')
    c.cumple('COGS sin reglas que se cumplan', lambda: callado(lambda: singletons(-1, 10)(5)), 'nada en pantalla')


@p.capa('El valor por defecto no aparece cuando no toca',
        'Hay un resultado bueno, pero se devuelve default.', mirar=MIRAR)
def _(c):
    CERO = [(-1, 'El resultado correcto es 0, y para Python 0 cuenta como falso. Hay que decidir por si se cumplió alguna regla, '
                 'no por el resultado.')]
    P = fz('Polygon')
    c.da('un triángulo centrado en 0, con default = -1', lambda: una_salida([P((-5, 0), (0, 1), (5, 0))], ['temp is hot'], default=-1)(38), 0, 1e-9, CERO)
    c.da('COGS con un único Singleton(0), con default = -1', lambda: singletons(-1, 0)(38), 0, 1e-9, CERO)
    c.da('default = 0 cuando no se cumple ninguna regla', lambda: mamdani(
        ['if temp is hot then tm is large'], con_salida(defuzzification='COG', default=0)).compute({'temp': 5}), 0, 0, [
        (lambda r: r is None, 'default = 0 también es un valor válido.')])
    c.da('COGS: 10 con fuerza 0.6 y 20 con fuerza 0.4', lambda: singletons(-1, 10, 20)(33), 14, 1e-9)
    for m, v in (('COG', sample_real(33)), ('LM', 28), ('RM', 40)):
        c.da(f'sample.py con temp = 33 y método {m}', lambda: mamdani(s=con_salida(defuzzification=m, default=-1)).compute({'temp': 33}), v, 1e-3)


p.ejecutar()
