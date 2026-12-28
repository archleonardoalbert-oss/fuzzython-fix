# M22 · MEDIO · Un «with» en medio del consecuente cambia el peso de toda la regla
#
# Qué pasa: rules/parser.py:68-81. El analizador acepta un `with` detrás de cada conclusión, pero la
# regla solo guarda un peso, el último que lee. En `tm is short with 0.2 , tm is large with 0.9` las dos
# conclusiones se calculan con 0.9, y en `tm is short with 0.2 , tm is large` las dos con 0.2, sin aviso.
#
# En FCL el peso es de la regla entera y va al final. Para dar un peso a cada conclusión se escriben
# dos reglas.
#
# Solucionado cuando: un `with` que no está al final lanza un error que lo explica, y el peso al final
# de la regla sigue valiendo para todas sus conclusiones.
from _comun import *

inicio('M22', 'Medio', 'Varios «with» en una regla')

CORTO, LARGO = pl((0, 1), (10, 1), (15, 0)), pl((25, 0), (30, 1), (40, 1))


def calcula(*reglas):
    return numero(mamdani(list(reglas)).compute({'temp': 38}))


def esperado(corto, largo):
    return cog(agregado([(CORTO, corto), (LARGO, largo)]), 0, 40)


@prueba('Dos «with» en una regla: error que menciona «with»')
def _():
    espera_error(lambda: calcula('if temp is hot then tm is short with 0.2 , tm is large with 0.9'), contiene=['with'])

@prueba('Un solo «with» detrás de la primera conclusión: error que menciona «with»')
def _():
    espera_error(lambda: calcula('if temp is hot then tm is short with 0.2 , tm is large'), contiene=['with'])

@prueba('Control: un «with» al final vale para las dos conclusiones')
def _():
    r = calcula('if temp is hot then tm is short , tm is large with 0.5')
    return cerca(r, esperado(0.5, 0.5), 1e-3, 'COG')

@prueba('Control: dos reglas con pesos distintos dan a cada conclusión el suyo')
def _():
    r = calcula('if temp is hot then tm is short with 0.2', 'if temp is hot then tm is large with 0.9')
    return cerca(r, esperado(0.2, 0.9), 1e-3, 'COG')

@prueba('Control: una sola conclusión con peso, terminada en «;»')
def _():
    return cerca(calcula('if temp is hot then tm is large with 0.5;'), esperado(0, 0.5), 1e-3, 'COG')

fin()
