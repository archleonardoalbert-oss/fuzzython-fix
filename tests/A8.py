# A8 · En FCL, el peso 0 cuenta como peso 1.
# Se ejecuta tal cual: python3 tests/A8.py
from _capas import *

p = Problema('A8', 'En FCL, el peso 0 cuenta como peso 1', clases=['load_from_string', 'MamdaniSystem'])

MIRAR = [('store/FCL.g', 'Rule.get_rule(c1, c2'), ('store/FCLParser.py', 'Rule.get_rule(c1, c2')]
OTRA = 'RULE 2: IF temp IS hot THEN tm IS short;'


def con_peso(w, otra=OTRA, tipo='', conclusion='tm IS large'):
    con = f' WITH {w}' if w is not None else ''
    return lambda: fcl(f'RULE 1: IF temp IS hot THEN {conclusion}{con}; {otra}', tipo=tipo).compute({'temp': 38})


def esperado(w):
    return cog(agregado([(LARGE, w), (SHORT, 1.0)]), 0, 40)


def pistas(viejo=None):
    malas = sin_regenerar()
    r = [(lambda r: True, 'La gramática FCL.g ha cambiado, pero los archivos generados son los de antes. Falta regenerarlos con ANTLR.')] if malas else []
    r.append(('nonetype', 'La regla que no lleva WITH se ha quedado sin peso: le llega None. Solo en ese caso hay que poner 1.'))
    return r + ([(viejo, 'El 0 se convierte en 1. «w or 1» no pregunta si hay peso: para Python, 0 cuenta como falso, igual que no haber escrito nada.')]
                if viejo is not None else [])


@p.capa('WITH 0.0 anula la regla', 'El 0 escrito por el usuario se trata como si no hubiera escrito nada.', mirar=MIRAR)
def _(c):
    for w in ('0.0', '0', '0.00'):
        c.da(f'una regla hacia large WITH {w} y otra hacia short', con_peso(w), cog(SHORT, 0, 15), 1e-3, pistas(20.0))
    c.da('una única regla WITH 0.0: sale el DEFAULT, que es 0', con_peso('0.0', ''), 0, 1e-9, pistas(101 / 3))


@p.capa('Sin WITH, el peso sigue siendo 1',
        'El 0 ya va bien, pero ahora falla la regla que no lleva peso. Cuando no se escribe WITH, el peso llega como None, y solo entonces toca poner 1.', mirar=MIRAR)
def _(c):
    c.da('una regla sin WITH y otra hacia short', con_peso(None), 20.0, 1e-3, pistas())
    c.da('una única regla sin WITH', con_peso(None, ''), 101 / 3, 1e-3, pistas())
    c.da('una regla WITH 1.0 y otra hacia short', con_peso('1.0'), 20.0, 1e-3)


@p.capa('Los demás pesos, igual que en Python', 'FCL y Python no dan lo mismo para el mismo peso.', mirar=MIRAR)
def _(c):
    for w in ('0.1', '0.25', '0.5', '0.75', '0.9', '1', '0'):
        c.da(f'FCL: large WITH {w} y short', con_peso(w), esperado(float(w)), 1e-3)
        c.da(f'Python: large with {w} y short', lambda: mamdani([f'if temp is hot then tm is large with {w}', 'if temp is hot then tm is short']).compute({'temp': 38}),
             esperado(float(w)), 1e-3)


@p.capa('También en Sugeno', 'En Mamdani va bien y en Sugeno no.', mirar=MIRAR)
def _(c):
    for w in (0, 0.5, 1):
        c.da(f'Sugeno en FCL: «THEN 10 WITH {w}» y «THEN 4»', con_peso(float(w), 'RULE 2: IF temp IS hot THEN 4;', '_SUGENO_', '10'), (10 * w + 4) / (w + 1), 1e-9)


@p.capa('El cambio está en la gramática, no solo en el parser',
        'Funciona, pero el cambio está hecho solo en FCLParser.py, que es un archivo generado. La próxima vez que se genere se perderá.', mirar=MIRAR)
def _(c):
    c.cumple('comparar store/FCL.g con los archivos generados', lambda: 'no coinciden: ' + ', '.join(sin_regenerar()[:4]) if sin_regenerar() else None, 'que coincidan')


p.ejecutar()
