# C4 · Las fórmulas Sugeno escritas en FCL se leen mal.
# Se ejecuta tal cual: python3 tests/C4.py
import tempfile

from _capas import *

p = Problema('C4', 'Las fórmulas Sugeno escritas en FCL se leen mal', clases=['load_from_string', 'SugenoSystem'])


def formula(f, temp=38):
    return lambda: fcl(f'RULE 1: IF temp IS hot THEN {f};', tipo='_SUGENO_').compute({'temp': temp})


def con_formulas(c, casos, pistas=(), temp=38):
    for f, esperado in casos:
        c.da(f'THEN {f}, con temp = {temp}', formula(f, temp), esperado, 1e-9, [*regenerar(), *pistas])


def regenerar():
    malas = sin_regenerar()
    if malas:
        return [(lambda r: True, 'La gramática FCL.g ha cambiado, pero los archivos generados son los de antes '
                                 f'({", ".join(malas[:3])}). Falta regenerarlos con ANTLR.'),
                (Exception, 'La gramática FCL.g y los archivos generados no coinciden '
                            f'({", ".join(malas[:3])}). Hay que regenerarlos con ANTLR.')]
    return []


MIRAR = [('store/FCL.g', 'REAL_LITERAL	:'), ('store/FCL.g', 'INTEGRAL_LITERAL	:'), ('store/FCL.g', 'sc=sconclusion')]
SIGNO = 'El signo se lee pegado al número: «+2» llega como una sola pieza, y dos números seguidos no encajan en ninguna ' \
        'regla. El signo no debería formar parte del número en el lexer.'


@p.capa('Las fórmulas con espacios se leen bien', 'Antes de tocar la gramática estas fórmulas ya funcionaban.', mirar=MIRAR)
def _(c):
    con_formulas(c, [('temp*0.6 + 2', 24.8), ('temp - 1', 37), ('temp / 2', 19), ('5', 5), ('temp', 38), ('2 * temp - 0.5', 75.5)])


@p.capa('El + y el - no se pierden al ir pegados', SIGNO, mirar=MIRAR[:2])
def _(c):
    con_formulas(c, [('temp*0.6+2', 24.8), ('temp-1', 37), ('2+temp*0.6', 24.8), ('temp+1', 39), ('temp*2-1.5+3', 77.5),
                     ('temp -1', 37), ('temp- 1', 37), ('10-temp', -28)],
                 pistas=[(22.8, 'Se pierde el +2. ' + SIGNO), (Exception, SIGNO)])


@p.capa('Los números negativos siguen existiendo',
        'Al sacar el signo del número, los negativos han dejado de leerse. Hay que admitir un signo opcional delante '
        'del número allí donde toca un número (regla numeric_literal).', mirar=[('store/FCL.g', 'numeric_literal')])
def _(c):
    con_formulas(c, [('-5', -5), ('-5+temp', 33), ('temp*-1', -38), ('temp*-0.5+1', -18), ('+3', 3)])

    def terminos():
        t = texto_fcl().replace('TERM short := (0, 1)', 'TERM short := (-10, 1)').replace('DEFAULT := 0', 'DEFAULT := -1.5')
        return cargar_fcl(t.replace('THEN tm IS large', 'THEN tm IS short'))
    c.da('un término que empieza en (-10, 1)', lambda: terminos().compute({'temp': 38}),
         cog(pl((-10, 1), (10, 1), (15, 0)), -10, 15), 1e-3)
    c.da('DEFAULT := -1.5 cuando no se cumple ninguna regla', lambda: terminos().compute({'temp': 25}), -1.5)

    def separado():
        try:
            r = numero(formula('temp*- 5')())
        except Exception:
            return None
        if abs(r + 190) > 1e-9:
            return f'{r}'
    c.cumple('THEN temp*- 5, con un espacio tras el signo', separado, '-190, o un error que lo rechace')


@p.capa('** y // se leen enteros',
        'El operador doble llega partido: la etiqueta del operador solo guarda uno de los dos signos.', mirar=MIRAR[2:])
def _(c):
    OBJETO = [('unsupported operand', 'La fórmula ya se lee bien. Lo que falta es calcularla: recibe objetos Variable, que '
                                      'no saben hacer ** ni //. Se resuelve con el arreglo completo de C6 (guía 1, página 9), '
                                      'que le da los números.')]
    MITAD = 'Se lee un solo signo: ** se queda en *, y // en /. La etiqueta del operador guarda solo una de las dos piezas.'
    con_formulas(c, [('temp ** 2', 1444), ('temp**2', 1444), ('temp**2+1', 1445), ('2*temp**2', 2888)],
                 [*OBJETO, (76, MITAD), (77, MITAD), (152, MITAD)])
    con_formulas(c, [('temp // 2', 19), ('temp//2', 19), ('temp//4*2', 18)], [*OBJETO, (19.5, MITAD), (19.5, MITAD)], temp=39)


@p.capa('Cien fórmulas distintas dan lo mismo que en Python',
        'Alguna combinación de operadores y espacios se lee mal.', mirar=MIRAR)
def _(c):
    r = al_azar(4)
    for _ in range(100):
        temp, partes = r.choice([36, 37, 38, 40]), [r.choice(['temp', '2', '3', '0.5', '1.25', '10'])]
        for _ in range(r.randint(1, 4)):
            hueco = r.choice(['', '', ' '])
            partes += [hueco, r.choice(['+', '-', '*', '/', '+', '-', '//']), hueco, r.choice(['temp', '2', '3', '0.5', '1.25', '10'])]
        f = ''.join(partes)
        c.da(f'THEN {f}, con temp = {temp}', formula(f, temp), eval(f, {'temp': temp}), 1e-6)


@p.capa('Guardar con dump() y volver a leer no cambia el resultado',
        'La fórmula cambia al pasar por el archivo.', mirar=[('store/FCL.g', 'sc=sconclusion')])
def _(c):
    for f, esperado in (('temp*0.6+2', 24.8), ('temp-1', 37), ('temp*2-1.5', 74.5)):
        def ida_y_vuelta():
            with tempfile.TemporaryDirectory() as d:
                ruta = str(Path(d, 's.fcl'))
                sugeno([f'if temp is hot then z = {f}']).dump(ruta)
                return fz('load_from_file')(ruta).compute({'temp': 38})
        c.da(f'guardar «z = {f}» y volver a leerlo', ida_y_vuelta, esperado, 1e-9)


@p.capa('La gramática y los archivos generados van a la par',
        'El parser funciona, pero no sale de esta gramática. Si se cambió a mano, la próxima generación borrará el arreglo.',
        mirar=['store/FCL.g', 'store/FCLParser.py'])
def _(c):
    c.cumple('comparar store/FCL.g con FCLLexer.py y FCLParser.py',
             lambda: 'no coinciden: ' + ', '.join(sin_regenerar()[:4]) if sin_regenerar() else None, 'que coincidan')


p.ejecutar()
