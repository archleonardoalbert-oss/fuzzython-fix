# C7 · Si falta una entrada, se usa la de la llamada anterior.
# Se ejecuta tal cual: python3 tests/C7.py
from _capas import *

p = Problema('C7', 'Si falta una entrada, se usa la de la llamada anterior')

MIRAR = [('systems/system.py', 'def fuzzify'), ('systems/system.py', 'def input_variables')]
NUMERO = [(lambda r: r is not None, 'Se calcula igualmente, con el valor que quedó de la llamada anterior. Nadie compara las '
                                    'entradas que hacen falta con las que han llegado.')]
NADA = [("'nonetype'", 'Ya no se usa el valor viejo, pero el cálculo sigue adelante sin él y falla más tarde, con un mensaje que '
                       'no ayuda. Hay que comprobarlo antes de calcular y decir qué falta.'),
        ('keyerror', 'Falta la entrada y salta un KeyError suelto. El mensaje tiene que decir qué variable falta.')]


def con_humedad(tipo=None):
    s = escenario()
    s['humedo'] = fz('Adjective')('humedo', fz('Polygon')((50, 0), (90, 1)))
    s['hum'] = var('hum', s['humedo'])
    return s


def dos_entradas():
    return mamdani(['if temp is hot and hum is humedo then tm is large'], con_humedad())


def tras(sistema, primera, segunda):
    def f():
        m = sistema()
        m.compute(primera)
        return m.compute(segunda)
    return f


@p.capa('Con todas las entradas, calcula', 'Se rechazan llamadas que están completas.', mirar=MIRAR)
def _(c):
    c.da('compute con temp = 33', lambda: mamdani().compute({'temp': 33}), sample_real(33), 1e-3)
    c.da('dos entradas, temp = 38 y hum = 70', lambda: dos_entradas().compute({'temp': 38, 'hum': 70}),
         cog(lambda x: min(LARGE(x), 0.5), 25, 40), 1e-3)


@p.capa('Si falta después de una llamada buena, hay un error',
        'El valor de cada entrada se queda guardado en su variable y nadie comprueba que haya llegado uno nuevo.', mirar=MIRAR)
def _(c):
    c.rechaza("compute({'temp': 33}) y después compute({})", tras(mamdani, {'temp': 33}, {}), 'temp', [*NADA, *NUMERO])
    c.rechaza("dos entradas; la segunda vez falta «hum»", tras(dos_entradas, {'temp': 38, 'hum': 70}, {'temp': 38}), 'hum', [*NADA, *NUMERO])


@p.capa('Y también en la primera llamada, o con el nombre mal escrito',
        'El error tiene que salir siempre que falte una entrada, y nombrarla.', mirar=MIRAR)
def _(c):
    c.rechaza('compute({}) en un sistema recién creado', lambda: mamdani().compute({}), 'temp', [*NADA, *NUMERO])
    c.rechaza("compute({'tmep': 33}), con el nombre mal escrito", lambda: mamdani().compute({'tmep': 33}), 'temp', [*NADA, *NUMERO])
    c.rechaza("compute({'temp': 38}), sin «hum»", lambda: dos_entradas().compute({'temp': 38}), 'hum', [*NADA, *NUMERO])

    def dos_bloques(clase, uno, dos):
        s = con_humedad()
        return fz(clase)('m', bloque([f'if temp is hot then {uno}'], s, nombre='b1'), bloque([f'if hum is humedo then {dos}'], s, nombre='b2'))
    c.rechaza('dos bloques con entradas distintas, sin la del segundo', lambda: dos_bloques(
        'MamdaniSystem', 'tm is large', 'tm is short').compute({'temp': 38}), 'hum', [
        *NADA, *NUMERO, (lambda r: True, 'Solo se comprueban las entradas del primer bloque. Hay que mirar las de todo el sistema.')])
    # en Sugeno, porque en Mamdani los dos bloques todavía se mezclan (C6)
    c.da('dos bloques Sugeno, con las dos entradas', lambda: dos_bloques('SugenoSystem', 'z = 10', 'z = 20').compute({'temp': 38, 'hum': 90})['b1'], 10, 1e-9, [
        (Exception, 'Se rechaza una llamada completa. Cada bloque usa solo algunas de las entradas, y las que son de otro '
                    'bloque no sobran.')])


@p.capa('Sugeno y Tsukamoto también avisan',
        'Mamdani ya avisa, pero este sistema no. Si la comprobación está en System.fuzzify, vale para los tres.', mirar=MIRAR)
def _(c):
    c.rechaza('Sugeno: compute completo y después compute({})',
              tras(lambda: sugeno(['if temp is hot then z = temp*0.6 + 2']), {'temp': 38}, {}), 'temp')
    c.rechaza('Tsukamoto: compute completo y después compute({})',
              tras(lambda: tsukamoto(['t:if temp is hot then tm is large']), {'temp': 38}, {}), 'temp')


@p.capa('Un 0 es una entrada válida',
        'Se rechaza el 0. Seguramente se mira si el valor es «verdadero», y para Python 0 cuenta como falso. Hay que mirar si '
        'el nombre está.', mirar=MIRAR)
def _(c):
    for cero in (0, 0.0):
        c.da(f'compute con temp = {cero}', lambda: mamdani().compute({'temp': cero}), sample_real(0), 1e-3)
    c.da('Sugeno, temp + 7 con temp = 0', lambda: sugeno(['if temp is cold then z = temp + 7']).compute({'temp': 0}), 7)
    c.da('una entrada de más, que ninguna regla usa', lambda: mamdani().compute({'temp': 33, 'otra': 1}), sample_real(33), 1e-3, [
        (Exception, 'Ahora se rechazan las entradas que sobran, y antes se aceptaban. A7 necesita que se admitan: una fórmula '
                    'Sugeno puede usar una entrada que no está en el «si».')])


@p.capa('Después del error, el sistema sigue bien',
        'El error deja el sistema a medio cambiar. La comprobación tiene que ir antes de modificar nada.', mirar=MIRAR)
def _(c):
    def recuperado(sistema, buena, mala):
        def f():
            m = sistema()
            for _ in range(2):
                m.compute(buena)
                try:
                    m.compute(mala)
                except Exception:
                    pass
            return m.compute(buena)
        return f
    c.da('compute bueno, malo y bueno otra vez', recuperado(mamdani, {'temp': 33}, {}), sample_real(33), 1e-3)
    c.da('lo mismo con dos entradas', recuperado(dos_entradas, {'temp': 38, 'hum': 70}, {'temp': 5}),
         cog(lambda x: min(LARGE(x), 0.5), 25, 40), 1e-3)


@p.capa('El aviso sigue ahí al ejecutar con python -O',
        'La comprobación está hecha con assert, y Python los quita al ejecutar con -O. Mejor lanzar una excepción.', mirar=MIRAR)
def _(c):
    def optimizado():
        r = aislado('''
            m = mamdani()
            m.compute({'temp': 33})
            try:
                print('CALCULA', numero(m.compute({})))
            except Exception as e:
                print('AVISA')''', opciones=('-O',), parche_clock=True)
        if 'AVISA' not in r.stdout:
            return (r.stdout + r.stderr).strip().splitlines()[-1]
    c.cumple('compute({}) después de uno bueno, con python -O', optimizado, 'un error', t=60)


p.ejecutar()
