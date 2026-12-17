import code
import codeop
import tokenize
import io
import re
import pyrespañol
import sys


traducciones = {
    "si": "if",
    "sino": "else",
    "o_si": "elif",
    "desde": "for",
    "en": "in",
    "mientras": "while",
    "definir": "def",
    "devolver": "return",
    "importar": "import",
    "de": "from",
    "Verdadero": "True",
    "Falso": "False",
    "Nulo": "None",
    "y": "and",
    "o": "or",
    "no": "not",
    "interrumpir": "break",
    "continuar": "continue",
    "clase": "class",
    "intentar": "try",
    "excepto": "except",
    "finalmente": "finally",
    "con": "with",
    "como": "as",
    "es": "is",
    "omitir": "pass",
    "lanzar": "raise",
    "eliminar": "del",
    "afirmar": "assert",
    "global": "global",
    "no_local": "nonlocal",
    "ceder": "yield",
}


def traducir_ciclos(codigo):

    patron = (
        r"^([ \t]*)desde[ \t]+(\w+)[ \t]*=[ \t]*"
        r"(.+?)[ \t]+hasta[ \t]+"
        r"(.+?)"
        r"(?:[ \t]+paso[ \t]+(.+?))?[ \t]*:$"
    )

    def convertir(coincidencia):

        sangria = coincidencia.group(1)
        variable = coincidencia.group(2)
        inicio = coincidencia.group(3)
        fin = coincidencia.group(4)
        paso = coincidencia.group(5) or "1"

        return (
            f"{sangria}desde {variable} "
            f"en rango_inclusivo({inicio}, {fin}, {paso}):"
        )

    return re.sub(
        patron, convertir, codigo, flags=re.MULTILINE
    )


def traducir_colecciones(codigo):

    patron = r"^([ \t]*)por[ \t]+cada[ \t]+"

    return re.sub(
        patron,
        r"\1desde ",
        codigo,
        flags=re.MULTILINE
    )


def detectar_lineas_protegidas(codigo):

    protegidas = set()

    tokens = tokenize.generate_tokens(
        io.StringIO(codigo).readline
    )

    for token in tokens:

        if token.type == tokenize.STRING:

            inicio = token.start[0]
            fin = token.end[0]

            if inicio != fin:

                for linea in range(inicio, fin + 1):
                    protegidas.add(linea)

    return protegidas


def traducir_gramatica(codigo):

    protegidas = detectar_lineas_protegidas(codigo)

    resultado = []

    for numero, linea in enumerate(
        codigo.splitlines(keepends=True), 1
    ):

        if numero not in protegidas:

            linea = traducir_ciclos(linea)
            linea = traducir_colecciones(linea)

        resultado.append(linea)

    return "".join(resultado)


def corregir_gramatica(tokens):

    resultado = []
    i = 0

    while i < len(tokens):

        if i + 1 < len(tokens):

            if (
                tokens[i] == (tokenize.NAME, "not")
                and tokens[i + 1] == (tokenize.NAME, "is")
            ):
                resultado.append((tokenize.NAME, "is"))
                resultado.append((tokenize.NAME, "not"))

                i += 2
                continue

        resultado.append(tokens[i])
        i += 1

    return resultado


def traducir(codigo):

    codigo = traducir_gramatica(codigo)

    tokens = tokenize.generate_tokens(
        io.StringIO(codigo).readline
    )

    resultado = []

    for token in tokens:

        tipo = token.type
        palabra = token.string

        if tipo == tokenize.NAME:
            palabra = traducciones.get(
                palabra, palabra
            )

        resultado.append((tipo, palabra))

    resultado = corregir_gramatica(resultado)

    return tokenize.untokenize(resultado)


# Traducción de errores

errores = {
    ZeroDivisionError: "Error de división",
    NameError: "Error de nombre",
    ValueError: "Error de valor",
    TypeError: "Error de tipo",
    SyntaxError: "Error de sintaxis",
    IndexError: "Error de índice",
    KeyError: "Error de clave",
    FileNotFoundError: "Archivo no encontrado",
    AttributeError: "Error de atributo",
    ImportError: "Error de importación",
    PermissionError: "Error de permiso",
    IndentationError: "Error de sangría",
    RuntimeError: "Error de ejecución",
    ModuleNotFoundError: "Módulo no encontrado",
}


def traducir_error(error):

    nombre = errores.get(
        type(error), "Error desconocido"
    )

    mensaje = str(error)

    traducciones_mensajes = {
        "division by zero": "No se puede dividir entre cero",
        "after": "después de",
        "statement on line": "en la línea",
        "<input>": "<entrada>",
        "line ": "línea ",
        "is not defined": "no está definido",
        "name ": "El nombre ",
        "invalid syntax": "Sintaxis incorrecta",
        "list index out of range": "Índice fuera de la lista",
        "invalid literal for int()": "Valor inválido para convertir a entero",
        "with base": "con base",
        "No module named": "No existe el módulo",
        "unexpected indent": "Sangría inesperada",
        "expected an indented block": "Se esperaba un bloque con sangría",
        "range() arg 3 must not be zero": "El paso del ciclo no puede ser cero",
    }

    for original, traduccion in traducciones_mensajes.items():
        mensaje = mensaje.replace(original, traduccion)
        
    if isinstance(error, SyntaxError):

        for español, ingles in traducciones.items():
            mensaje = mensaje.replace(
                f"'{ingles}'",
                f"'{español}'"
        )

    return f"{nombre}: {mensaje}"


# Lectura y ejecución del programa

class ConsolaPyEspañol(code.InteractiveConsole):

    def showtraceback(self):
        error = sys.exc_info()[1]
        print(traducir_error(error))

    def showsyntaxerror(self, filename=None):
        error = sys.exc_info()[1]
        print(traducir_error(error))

def consola_interactiva():

    entorno = {
        nombre: valor
        for nombre, valor in vars(pyrespañol).items()
        if not nombre.startswith("_")
    }

    entorno["__name__"] = "__main__"

    print("PyEspañol - Consola interactiva")
    print("Escribe salir() para cerrar la consola.")

    consola = ConsolaPyEspañol(entorno)
    bloque = []

    while True:

        try:
            indicador = "... " if bloque else ">>> "
            instruccion = input(indicador)

            if instruccion.strip() == "salir()":
                break

            bloque.append(instruccion)

            codigo = "\n".join(bloque)

            try:
                codigo_traducido = traducir(codigo)

            except tokenize.TokenError:
                continue

            compilado = codeop.compile_command(codigo_traducido)

            if compilado is None:
                continue

            consola.runcode(compilado)

            bloque.clear()

        except KeyboardInterrupt:
            bloque.clear()
            consola.resetbuffer()
            print("\nInstrucción cancelada.")

        except EOFError:
            break

        except Exception as error:
            bloque.clear()
            print(traducir_error(error))
if __name__ == "__main__":

    if len(sys.argv) > 1:
        nombre_archivo = sys.argv[1]
    else:
        consola_interactiva()
        sys.exit(0)

    # Selección del modo de ejecución

    if len(sys.argv) > 2:
        modo = sys.argv[2]
    else:
        modo = "completo"

    # Validación del modo

    if modo not in ("ejecutar", "traducir", "completo"):
        print("Error: modo de ejecución desconocido.")
        print("Modos disponibles: ejecutar, traducir, completo")
        sys.exit(1)

    try:

        with open(nombre_archivo, "r", encoding="utf-8") as archivo:
            codigo = archivo.read()

        codigo_traducido = traducir(codigo)

        # Mostrar el código traducido

        if modo == "traducir" or modo == "completo":
            print("Código traducido:")
            print(codigo_traducido)

        # Mostrar encabezado del resultado

        if modo == "completo":
            print("Resultado:")

        # Ejecutar el programa

        if modo == "ejecutar" or modo == "completo":

            entorno = {
                nombre: valor
                for nombre, valor in vars(pyrespañol).items()
                if not nombre.startswith("_")
            }

            entorno["__name__"] = "__main__"

            exec(codigo_traducido, entorno)

    except Exception as error:
        print(traducir_error(error))
        sys.exit(1)