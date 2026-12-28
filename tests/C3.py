# C3 · Un FCL con errores se carga a medias, sin avisar.
# Se ejecuta tal cual: python3 tests/C3.py
import tempfile

from _capas import *

p = Problema('C3', 'Un FCL con errores se carga a medias, sin avisar', clases=['load_from_string', 'load_from_file'])

cargar = lambda texto: fz('load_from_string')(texto)
BIEN = 'RULE 1: IF temp IS hot THEN tm IS large;'
regla = texto_fcl


def linea(texto, trozo):
    return str(next(i for i, l in enumerate(texto.splitlines(), 1) if trozo in l))


PISTAS = [
    (lambda r: r is None, 'Sigue devolviendo None: el error se atrapa y se imprime, pero no llega a quien llamó.'),
    (lambda r: r is not None, 'El error de sintaxis se escribe en la consola y se pierde. El lexer y el parser no lanzan '
                              'excepciones: hay que recoger sus mensajes y mirar al final si hubo alguno.'),
]


@p.capa('Un FCL correcto se sigue leyendo',
        'Ahora se rechazan archivos que están bien.', mirar=[('store/reader.py', 'def __load')])
def _(c):
    c.da('un FCL Mamdani correcto, con temp = 38', lambda: cargar(regla()).compute({'temp': 38}), 101 / 3, 1e-3)
    c.da('el mismo con WITH 0.5', lambda: cargar(regla(BIEN[:-1] + ' WITH 0.5;')).compute({'temp': 38}),
         cog(lambda x: min(LARGE(x), 0.5), 25, 40), 1e-3)
    c.da('un FCL Sugeno correcto, con temp = 38',
         lambda: cargar(regla('RULE 1: IF temp IS hot THEN temp*0.6 + 2;', tipo='_SUGENO_')).compute({'temp': 38}), 24.8)
    c.da('el mismo Mamdani con un comentario (* así *)',
         lambda: cargar(regla('(* una nota *) ' + BIEN)).compute({'temp': 38}), 101 / 3, 1e-3)


@p.capa('Los errores de sintaxis lanzan un error',
        'El parser encuentra algo que no entiende, lo escribe en la consola y sigue.',
        mirar=[('store/reader.py', 'function_block_declaration()')])
def _(c):
    t = regla('RULE 1: IF temp IS hot THEN tm IS large WITH ;')
    c.rechaza('leer una regla con WITH sin número', lambda: cargar(t), pistas=PISTAS)
    c.rechaza('leer una regla sin THEN', lambda: cargar(regla('RULE 1: IF temp IS hot tm IS large;')), pistas=PISTAS)
    c.rechaza('leer una regla sin el punto y coma final', lambda: cargar(regla(BIEN[:-1])), pistas=PISTAS)
    c.rechaza('leer un archivo cortado, sin END_FUNCTION_BLOCK',
              lambda: cargar(regla().replace('END_FUNCTION_BLOCK', '')), pistas=PISTAS)
    c.rechaza('leer una palabra que no existe (FOOBAR temp;)',
              lambda: cargar(regla().replace('FUZZIFY temp', 'FOOBAR temp;\nFUZZIFY temp', 1)), pistas=PISTAS)
    c.rechaza('leer un peso mal escrito, WITH 0.5x', lambda: cargar(regla(BIEN[:-1] + ' WITH 0.5x;')), pistas=PISTAS)
    c.rechaza('leer una fórmula Sugeno mal escrita, temp * * ',
              lambda: cargar(regla('RULE 1: IF temp IS hot THEN temp * * ;', tipo='_SUGENO_')), pistas=PISTAS)

    def mamdani_bien_escrito():
        try:
            s = cargar(regla(tipo='_MAMDANI_'))
        except Exception:
            return None                     # rechazarlo es correcto mientras no se arregle M19
        r = s and s.compute({'temp': 38})
        if not r or abs(numero(r) - 101 / 3) > 1e-3:
            return f'un sistema que calcula {r}'
    c.cumple('leer FUNCTION_BLOCK _MAMDANI_', mamdani_bien_escrito, 'un error, o un sistema que calcule bien', pistas=[
        (str, 'El parser se pierde en la primera línea y devuelve un sistema vacío, sin decir nada.')])


@p.capa('También los que solo ve el lexer',
        'El parser ya avisa, pero el lexer no. Un carácter extraño lo descarta el lexer antes de que el parser lo vea: '
        'hay que recoger los mensajes de los dos.', mirar=[('store/reader.py', 'FCLLexer(')])
def _(c):
    for s in ('@', '#', '%', '!'):
        c.rechaza(f'leer un FCL correcto con un {s} suelto', lambda: cargar(regla(BIEN + f' {s}')))
        c.rechaza(f'leer un {s} en mitad de una regla', lambda: cargar(regla(BIEN.replace('hot', f'hot {s}'))))


@p.capa('Los nombres que no existen también, y el mensaje los dice',
        'La regla usa un nombre que no está declarado. El error tiene que llegar a quien llamó y decir cuál es.',
        mirar=[('store/reader.py', 'except')])
def _(c):
    pistas = [('foobar', 'El mensaje trae los errores de otro archivo, leído antes. La lista de mensajes tiene que empezar '
                         'vacía en cada lectura.'), PISTAS[0]]
    c.rechaza('leer una regla con la variable «presion», sin declarar',
              lambda: cargar(regla('RULE 1: IF presion IS hot THEN tm IS large;')), 'presion', pistas)
    c.rechaza('leer una regla con el término «tibio», que temp no tiene',
              lambda: cargar(regla('RULE 1: IF temp IS tibio THEN tm IS large;')), 'tibio', pistas)
    c.rechaza('leer una conclusión con el término «enorme», que tm no tiene',
              lambda: cargar(regla('RULE 1: IF temp IS hot THEN tm IS enorme;')), 'enorme', pistas)


@p.capa('El mensaje dice en qué línea está',
        'Hay un error, pero no dice dónde. Los mensajes del lexer y del parser ya traen la línea y la columna: basta '
        'con incluirlos.', mirar=[('store/reader.py', 'raise')])
def _(c):
    def caso(que, t, trozo):
        c.rechaza(f'leer {que}, en la línea {linea(t, trozo)}', lambda: cargar(t), linea(t, trozo),
                  pistas=[('attributeerror', 'Sale un error de Python que es consecuencia del de sintaxis. Conviene mostrar '
                                             'primero el de sintaxis, que es la causa.'),
                          ('nonetype', 'Sale un error de Python que es consecuencia del de sintaxis. Conviene mostrar '
                                       'primero el de sintaxis, que es la causa.')])
    caso('WITH sin número', regla('RULE 1: IF temp IS hot THEN tm IS large WITH ;'), 'RULE 1')
    caso('un @ suelto', regla(BIEN + ' @'), 'RULE 1')
    caso('una regla a la que le falta el término', regla('RULE 1: IF temp IS THEN tm IS large;'), 'RULE 1')
    t = regla().replace('TERM hot := (30, 0)', 'TERM hot := (30 0)')
    caso('un punto sin coma', t, 'TERM hot')


@p.capa('Un error no estropea la lectura siguiente, ni load_from_file',
        'La lectura guarda algo de una vez para otra, o load_from_file va por otro camino.',
        mirar=[('store/reader.py', 'def load_from_file')])
def _(c):
    mal = regla('RULE 1: IF temp IS hot THEN tm IS large WITH ;')

    def seguidas():
        for _ in range(2):
            try:
                cargar(mal)
            except Exception:
                pass
        return cargar(regla()).compute({'temp': 38})
    c.da('leer un FCL correcto después de dos incorrectos', seguidas, 101 / 3, 1e-3, pistas=[
        (Exception, 'Los mensajes del archivo anterior siguen guardados. La lista tiene que empezar vacía en cada lectura.')])
    with tempfile.TemporaryDirectory() as d:
        bueno, malo = Path(d, 'bueno.fcl'), Path(d, 'malo.fcl')
        bueno.write_text(regla()); malo.write_text(mal)
        c.da('leer un archivo correcto con load_from_file',
             lambda: fz('load_from_file')(str(bueno)).compute({'temp': 38}), 101 / 3, 1e-3)
        c.rechaza('leer un archivo incorrecto con load_from_file', lambda: fz('load_from_file')(str(malo)), pistas=PISTAS)


p.ejecutar()
