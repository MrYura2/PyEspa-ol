import sys
import json
import tokenize
import ast
import builtins
import symtable
import difflib
import io
import pyrespañol

from traductor import traducir, traducir_error


def analizar_semantica(codigo, original):

    arbol = ast.parse(codigo)

    tabla = symtable.symtable(
        codigo,
        "programa.pye",
        "exec"
    )

    conocidos = set(dir(builtins))

    conocidos.update(
        nombre for nombre in vars(pyrespañol)
        if not nombre.startswith("_")
    )

    conocidos.add("__name__")

    for simbolo in tabla.get_symbols():

        if (
            simbolo.is_assigned()
            or simbolo.is_imported()
            or simbolo.is_namespace()
        ):
            conocidos.add(simbolo.get_name())

    for nodo in ast.walk(arbol):

        if isinstance(nodo, ast.ImportFrom):

            if any(alias.name == "*" for alias in nodo.names):
                return []

    try:
        tokens = list(tokenize.generate_tokens(
            io.StringIO(original).readline
        ))
    except (tokenize.TokenError, IndentationError):
        tokens = []

    errores = []

    for instruccion in arbol.body:

        if isinstance(instruccion, (ast.Expr, ast.Assign)):
            expresion = instruccion.value
        else:
            continue

        if not isinstance(expresion, ast.Call):
            continue

        elementos = [
            expresion.func,
            *expresion.args,
            *(argumento.value for argumento in expresion.keywords)
        ]

        for nodo in elementos:

            if not isinstance(nodo, ast.Name):
                continue

            nombre = nodo.id

            if nombre not in conocidos:

                mensaje = f"El nombre '{nombre}' no está definido."

                similares = difflib.get_close_matches(
                    nombre,
                    sorted(conocidos),
                    n=1,
                    cutoff=0.65
                )

                if similares:
                    mensaje += f" ¿Quisiste decir '{similares[0]}'?"

                error = {
                    "linea": nodo.lineno,
                    "mensaje": mensaje,
                    "codigo": "nombre_no_definido"
                }

                coincidencias = [
                    token for token in tokens
                    if token.type == tokenize.NAME
                    and token.string == nombre
                    and token.start[0] == nodo.lineno
                ]

                if len(coincidencias) == 1:

                    token = coincidencias[0]

                    error["inicio"] = token.start[1]
                    error["fin"] = token.end[1]

                errores.append(error)

    return errores


def analizar(codigo):

    try:

        codigo_traducido = traducir(codigo)

        compile(codigo_traducido, "programa.pye", "exec")

        return analizar_semantica(codigo_traducido, codigo)

    except SyntaxError as error:

        mensaje = traducir_error(error)

        if error.msg == "expected ':'":
            mensaje = "Faltan los dos puntos (:)."

        elif "expected an indented block" in error.msg:
            mensaje = "Se esperaba un bloque con sangría."

        elif "was never closed" in error.msg:
            mensaje = "Hay un símbolo de apertura sin cerrar."

        return [{
            "linea": error.lineno or 1,
            "mensaje": mensaje
        }]

    except tokenize.TokenError as error:

        return [{
            "linea": error.args[1][0],
            "mensaje": "Instrucción o cadena de texto incompleta."
        }]


if __name__ == "__main__":

    codigo = sys.stdin.read()
    resultado = analizar(codigo)

    print(json.dumps(resultado, ensure_ascii=False))