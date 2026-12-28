# A7 · Una regla Sugeno puede ejecutar cualquier código.
# Se ejecuta tal cual: python3 tests/A7.py
import tempfile

from _capas import *

p = Problema('A7', 'Una regla Sugeno puede ejecutar cualquier código', clases=['SugenoSystem', 'RuleBlock'])

MIRAR = [('rules/srule.py', 'eval('), ('rules/srule.py', 'def compute'), ('rules/srule.py', 'def __init__')]


def otra():
    return {n: var(n, fz('Adjective')('algo_' + n, fz('Polygon')((0, 1), (10, 1)))) for n in ('p', 'q')}


def regla(f, **entradas):
    return lambda: sugeno([f's:if temp is hot then z = {f}'], otra()).compute({'temp': 38, **entradas})


@p.capa('Las fórmulas sencillas se calculan', 'Son fórmulas que ya funcionaban antes de cambiar nada.', mirar=MIRAR)
def _(c):
    for f, v in (('5', 5), ('temp', 38), ('temp*0.6 + 2', 24.8), ('temp - 1', 37), ('100 - temp', 62), ('temp / 4', 9.5), ('(temp + 2)*3', 120),
                 ('2*(temp - (3 + 1))', 68), ('temp*-1', -38), ('temp+2*3', 44)):
        c.da(f'z = {f}, con temp = 38', regla(f), v, 1e-9, [
            (Exception, 'Al quitar eval se ha perdido algo. Hacen falta números, nombres, paréntesis y las operaciones + - * / // ** y el signo menos.')])


@p.capa('Lo que no es una fórmula se rechaza, y no se ejecuta',
        'La regla ejecuta código. eval no es una calculadora: hay que mirar el árbol de la fórmula y aceptar solo números, nombres y operaciones.', mirar=MIRAR)
def _(c):
    EJECUTA = 'El código de la regla se ha ejecutado de verdad: ha creado un archivo en el disco.'
    with tempfile.TemporaryDirectory() as d:
        for i, f in enumerate(("__import__('pathlib').Path(r'{m}').touch() or 1", "open(r'{m}', 'w').write('x')",
                               "eval(\"open(r'{m}', 'w').write('x')\")", "[open(r'{m}', 'w').write('x')][0]",
                               "(lambda: open(r'{m}', 'w').write('x'))()",
                               "[c for c in ().__class__.__base__.__subclasses__() if c.__name__ == '_wrap_close'][0]"
                               ".__init__.__globals__['popen'](r'touch {m}').read() or 1")):
            marca = Path(d, f'marca{i}')
            corta = f.replace("r'{m}'", 'archivo').replace("r'touch {m}'", "'touch archivo'")

            def intento():
                error = None
                try:
                    regla(f.replace('{m}', str(marca)))()
                except Exception as e:
                    error = e
                if marca.exists():
                    return 'se ha ejecutado'
                if error is None:
                    return 'se acepta la regla'
            c.cumple(f'z = {corta[:90]}', intento, 'un error, sin ejecutar nada', [
                (lambda r: 'ejecutado' in r and i == 5, 'Esta regla llega a ejecutar órdenes del sistema sin usar ninguna función por su nombre, a través de '
                                                        'los atributos. Vaciar __builtins__ no basta: hay que rechazar los atributos.'),
                (lambda r: 'ejecutado' in r, EJECUTA)])
    for f, por in (("len('abc')", 'una llamada a una función'), ('abs(temp)', 'una llamada a una función'), ('temp.value * 1', 'un atributo, con punto'),
                   ('temp.__class__', 'un atributo, con punto'), ("'a'", 'un texto'), ("'a' * 3", 'un texto'), ('[1, 2][0]', 'corchetes'),
                   ('(1, 2)', 'una lista de valores'), ('{1: 2}', 'llaves'), ('1 if temp else 2', 'un if'), ('temp > 3', 'una comparación'),
                   ('(p := 3)', 'una asignación'), ('[x for x in (1, 2)]', 'un bucle')):
        c.rechaza(f'z = {f}', regla(f), (), [(lambda r: True, f'Se acepta {por}. Es mejor una lista corta de lo que sí se admite que una de lo que no.')])


@p.capa('Se rechaza al crear la regla, no al usarla',
        'La fórmula no se comprueba hasta que la regla se cumple. Una regla mal escrita puede pasar meses sin que nadie la vea.',
        mirar=[('rules/srule.py', 'def __init__')])
def _(c):
    for f in ('noexiste(3)', "__import__('os')", 'temp.value', 'temp +', '2 temp'):
        c.rechaza(f'crear la regla «if temp is hot then z = {f}» y usarla con temp = 5, cuando no se cumple',
                  lambda: sugeno([f's:if temp is hot then z = {f}']).compute({'temp': 5}))


@p.capa('La fórmula ve todas las entradas',
        'La fórmula solo conoce las variables del «si». Tiene que recibir todos los valores que llegan a compute.',
        mirar=[('rules/srule.py', '_inputs ='), ('systems/sugeno.py', 'rule.compute(')])
def _(c):
    NOMBRE = [("name 'p' is not defined", 'Para la fórmula, p no existe: solo se le dan las variables que aparecen en el «si» de la regla.'),
              ("'p'", 'Para la fórmula, p no existe: solo se le dan las variables que aparecen en el «si» de la regla.')]
    for f, v in (('p*2', 6), ('temp + p*10', 68), ('(p + q)*temp', 380), ('q', 7)):
        c.da(f'if temp is hot then z = {f}, con p = 3 y q = 7', regla(f, p=3, q=7), v, 1e-9, NOMBRE)

    def cambia():
        m = sugeno(['s:if temp is hot then z = p*2'], otra())
        return [numero(m.compute({'temp': 38, 'p': k})) for k in (3, 5, 0)]
    c.cumple('el mismo sistema con p = 3, 5 y 0', lambda: None if (r := cambia()) == [6, 10, 0] else str(r), '[6, 10, 0]', NOMBRE)
    c.rechaza('z = p*2, sin dar p', regla('p*2'), 'p', [
        (lambda r: True, 'Falta una entrada que solo usa la fórmula, y se calcula igual.')])


@p.capa('También la potencia, la división entera y el signo menos',
        'Falta alguna operación. Hacen falta números, nombres, paréntesis y las operaciones + - * / // ** y el signo menos.', mirar=MIRAR)
def _(c):
    OBJETO = [('unsupported operand', 'La fórmula recibe el objeto Variable, que no sabe hacer esa operación. Hay que darle el número de la entrada.'),
              ('bad operand type', 'La fórmula recibe el objeto Variable, que no sabe hacer esa operación. Hay que darle el número de la entrada.')]
    for f, v in (('-temp + 40', 2), ('temp**2', 1444), ('temp // 5', 7), ('+temp', 38), ('-(temp - 40)', 2), ('1e-1*temp', 3.8),
                 ('temp*temp', 1444), ('2**3**2', 512), ('(-2)**2', 4)):
        c.da(f'z = {f}, con temp = 38', regla(f), v, 1e-9, OBJETO)


@p.capa('Ochenta fórmulas al azar dan lo mismo que en Python', 'Alguna combinación se calcula mal: mira el orden de las operaciones.', mirar=MIRAR)
def _(c):
    r = al_azar(7)

    def inventar(n):
        if n == 0:
            return r.choice(['temp', 'p', 'q', '2', '3', '0.5', '1.25'])
        a, b, op = inventar(r.randrange(n)), inventar(r.randrange(n)), r.choice(['+', '-', '*', '/', '+', '-', '*', '//'])
        return r.choice(['({}{}{})', '{} {} {}', '-{}{}{}', '{}{}({})']).format(a, op, b)
    hechas = 0
    while hechas < 80:
        f = inventar(3)
        try:
            v = eval(f, {'temp': 38, 'p': 3, 'q': 7})        # aquí sí se puede: la fórmula la escribe este test
        except ZeroDivisionError:
            continue
        hechas += 1
        c.da(f'z = {f}, con temp = 38, p = 3 y q = 7', regla(f, p=3, q=7), v, 1e-6)


@p.capa('Varias reglas y pesos en un sistema completo', 'Las fórmulas van bien por separado, pero el sistema no.', mirar=[('systems/sugeno.py', 'def inference')])
def _(c):
    c.da('0.4 de temp + p y 0.6 de p*q, con temp = 33', lambda: sugeno(
        ['if temp is normal then z = temp + p', 'if temp is hot then z = p*q'], otra()).compute({'temp': 33, 'p': 3, 'q': 7}), 0.4 * 36 + 0.6 * 21)
    c.da('una regla con peso 0.5 y otra con peso 1', lambda: sugeno(
        ['if temp is hot then z = 10 with 0.5', 'if temp is hot then z = p'], otra()).compute({'temp': 38, 'p': 1}), 4)

p.ejecutar()
