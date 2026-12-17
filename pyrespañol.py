mostrar = print
solicitar = input
entero = int
decimal = float
texto = str
longitud = len
rango = range
lista = list
diccionario = dict
tupla = tuple
conjunto = set
sumar = sum
maximo = max
minimo = min
ordenar = sorted
redondear = round
absoluto = abs
tipo = type
abrir = open
enumerar = enumerate

def rango_inclusivo(inicio, fin, paso=1):
    if paso > 0:
        return range(inicio, fin + 1, paso)
    else:
        return range(inicio, fin - 1, paso)

# Excepciones en español

Error = Exception
ErrorDeValor = ValueError
ErrorDeTipo = TypeError
ErrorDeNombre = NameError
ErrorDeIndice = IndexError
ErrorDeClave = KeyError
ErrorDeDivision = ZeroDivisionError
ErrorDeSintaxis = SyntaxError
ErrorDeImportacion = ImportError
ArchivoNoEncontrado = FileNotFoundError
ErrorDePermiso = PermissionError
ErrorDeAtributo = AttributeError
ErrorDeMemoria = MemoryError
ErrorDeEjecucion = RuntimeError