const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

function activate(context) {

    const diagnosticos =
        vscode.languages.createDiagnosticCollection("pyespanol");

    const temporizadores = new Map();

    // ==========================================
    // ANALIZADOR SINTACTICO Y SEMANTICO
    // ==========================================

    function analizar(documento) {

        if (documento.languageId !== "pyespanol") {
            return;
        }

        const version = documento.version;

        const analizador = path.join(
            context.extensionPath,
            "analizador.py"
        );

        const proceso = execFile(
            "python",
            ["-X", "utf8", analizador],
            {
                timeout: 10000,
                windowsHide: true
            },

            (error, stdout, stderr) => {

                if (
                    documento.isClosed ||
                    documento.version !== version
                ) {
                    return;
                }

                if (error) {
                    console.error(error, stderr);
                    return;
                }

                try {

                    const errores = JSON.parse(stdout);

                    const resultados = errores.map(e => {

                        const linea = Math.max(
                            0,
                            Math.min(
                                e.linea - 1,
                                documento.lineCount - 1
                            )
                        );

                        const textoLinea =
                            documento.lineAt(linea).text;

                        const fin =
                            textoLinea.trimEnd().length;

                        let rango =
                            documento.lineAt(linea).range;

                        const tienePosicion =
                            Number.isInteger(e.inicio) &&
                            Number.isInteger(e.fin);

                        // Localizar los dos puntos faltantes

                        if (
                            e.mensaje.includes("Faltan los dos puntos")
                        ) {

                            rango = new vscode.Range(
                                linea,
                                Math.max(0, fin - 1),
                                linea,
                                fin
                            );

                        }

                        // Localizar nombres incorrectos

                        else if (
                            e.codigo === "nombre_no_definido" &&
                            tienePosicion
                        ) {

                            const caracteres =
                                Array.from(textoLinea);

                            rango = new vscode.Range(
                                linea,
                                caracteres.slice(0, e.inicio).join("").length,
                                linea,
                                caracteres.slice(0, e.fin).join("").length
                            );
                        }

                        const diagnostico = new vscode.Diagnostic(
                            rango,
                            e.mensaje,
                            e.codigo === "nombre_no_definido"
                                ? vscode.DiagnosticSeverity.Warning
                                : vscode.DiagnosticSeverity.Error
                        );

                        diagnostico.source = "PyEspañol";

                        if (tienePosicion) {
                            diagnostico.code = e.codigo;
                        }

                        return diagnostico;

                    });

                    diagnosticos.set(
                        documento.uri,
                        resultados
                    );

                } catch (error) {
                    console.error(error);
                }
            }
        );

        proceso.stdin.on("error", console.error);

        proceso.stdin.end(
            documento.getText(),
            "utf8"
        );
    }

    // ==========================================
    // ANALISIS EN TIEMPO REAL
    // ==========================================

    function programarAnalisis(documento) {

        if (documento.languageId !== "pyespanol") {
            return;
        }

        const clave = documento.uri.toString();

        clearTimeout(temporizadores.get(clave));

        temporizadores.set(
            clave,
            setTimeout(() => {

                temporizadores.delete(clave);
                analizar(documento);

            }, 600)
        );
    }

    context.subscriptions.push(

        diagnosticos,

        vscode.workspace.onDidOpenTextDocument(
            programarAnalisis
        ),

        vscode.workspace.onDidChangeTextDocument(
            evento => programarAnalisis(evento.document)
        ),

        vscode.workspace.onDidCloseTextDocument(
            documento => {

                const clave = documento.uri.toString();

                clearTimeout(temporizadores.get(clave));
                temporizadores.delete(clave);

                diagnosticos.delete(documento.uri);
            }
        ),

        {
            dispose() {

                for (const timer of temporizadores.values()) {
                    clearTimeout(timer);
                }

                temporizadores.clear();
            }
        }
    );

    // ==========================================
    // CORRECCIONES RAPIDAS
    // ==========================================

    context.subscriptions.push(

        vscode.languages.registerCodeActionsProvider(

            "pyespanol",

            {
                provideCodeActions(documento, rango, contexto) {

                    const acciones = [];

                    for (const diagnostico of contexto.diagnostics) {

                        if (diagnostico.source !== "PyEspañol") {
                            continue;
                        }

                        // Corregir los dos puntos faltantes

                        if (
                            diagnostico.message.includes(
                                "Faltan los dos puntos"
                            )
                        ) {

                            const linea = documento.lineAt(
                                diagnostico.range.start.line
                            );

                            const texto = linea.text.trimEnd();

                            if (
                                texto.endsWith(":") ||
                                texto.includes("#")
                            ) {
                                continue;
                            }

                            const accion = new vscode.CodeAction(
                                "Agregar los dos puntos (:)",
                                vscode.CodeActionKind.QuickFix
                            );

                            accion.edit = new vscode.WorkspaceEdit();

                            accion.edit.insert(
                                documento.uri,
                                new vscode.Position(
                                    linea.lineNumber,
                                    texto.length
                                ),
                                ":"
                            );

                            accion.diagnostics = [diagnostico];
                            accion.isPreferred = true;

                            acciones.push(accion);
                        }

                        // Corregir nombres incorrectos

                        else if (
                            diagnostico.code === "nombre_no_definido"
                        ) {

                            const coincidencia = diagnostico.message.match(
                                /El nombre '([^']+)' no está definido\. ¿Quisiste decir '([^']+)'\?/
                            );

                            if (!coincidencia) {
                                continue;
                            }

                            const incorrecto = coincidencia[1];
                            const correcto = coincidencia[2];

                            if (
                                documento.getText(diagnostico.range) !==
                                incorrecto
                            ) {
                                continue;
                            }

                            const accion = new vscode.CodeAction(
                                "Cambiar '" + incorrecto +
                                "' por '" + correcto + "'",
                                vscode.CodeActionKind.QuickFix
                            );

                            accion.edit = new vscode.WorkspaceEdit();

                            accion.edit.replace(
                                documento.uri,
                                diagnostico.range,
                                correcto
                            );

                            accion.diagnostics = [diagnostico];

                            acciones.push(accion);
                        }
                    }

                    return acciones;
                }
            },

            {
                providedCodeActionKinds: [
                    vscode.CodeActionKind.QuickFix
                ]
            }
        )
    );

    // ==========================================
    // BOTON DE EJECUCION
    // ==========================================

    let terminalPyEspañol;

context.subscriptions.push(
    vscode.window.onDidCloseTerminal(terminal => {
        if (terminal === terminalPyEspañol) {
            terminalPyEspañol = undefined;
        }
    })
);
    async function ejecutarPyEspañol(modo) {

        const editor = vscode.window.activeTextEditor;

        if (!editor) {
            return;
        }

        const documento = editor.document;

        if (documento.languageId !== "pyespanol") {
            return;
        }

        const guardado = await documento.save();

        if (!guardado) {
            return;
        }

        const traductor = path.join(
            context.extensionPath,
            "traductor.py"
        );

        if (!terminalPyEspañol) {
    terminalPyEspañol = vscode.window.createTerminal({
        name: "PyEspañol",
        cwd: path.dirname(documento.uri.fsPath),
        shellPath: "powershell.exe"
    });
}

        const carpetaArchivo = path.dirname(documento.uri.fsPath);

        const comando =
            `Set-Location -LiteralPath '${carpetaArchivo.replace(/'/g, "''")}'; ` +
            `& python -X utf8 '${traductor.replace(/'/g, "''")}' '${documento.uri.fsPath.replace(/'/g, "''")}' '${modo}'`;

        terminalPyEspañol.show();
        terminalPyEspañol.sendText(comando);
    }

    context.subscriptions.push(
        vscode.commands.registerCommand(
            "pyespanol.ejecutar",
            () => ejecutarPyEspañol("ejecutar")
        ),
        vscode.commands.registerCommand(
            "pyespanol.traducir",
            () => ejecutarPyEspañol("traducir")
        ),
        vscode.commands.registerCommand(
            "pyespanol.completo",
            () => ejecutarPyEspañol("completo")
        )
    );

    // ==========================================
    // CATALOGO DE FUNCIONES
    // =========================================
    const ejemplos = {

        mostrar: 'mostrar("Hola mundo")',
        solicitar: 'nombre = solicitar("Tu nombre: ")',
        entero: 'entero("25")',
        decimal: 'decimal("3.14")',
        texto: 'texto(123)',
        longitud: 'longitud("Hola")',
        rango: 'rango(1, 10)',
        rango_inclusivo: 'rango_inclusivo(1, 10)',
        lista: 'lista(rango(5))',
        diccionario: 'diccionario(nombre="Yura")',
        tupla: 'tupla([1, 2, 3])',
        conjunto: 'conjunto([1, 2, 2, 3])',
        sumar: 'sumar([10, 20, 30])',
        maximo: 'maximo([10, 20, 30])',
        minimo: 'minimo([10, 20, 30])',
        ordenar: 'ordenar([3, 1, 2])',
        redondear: 'redondear(3.14159, 2)',
        absoluto: 'absoluto(-10)',
        tipo: 'tipo(123)',
        abrir: 'abrir("archivo.txt", "r")',
        enumerar: 'enumerar(["a", "b", "c"])'
    };

    // ==========================================
    // DOCUMENTACION EMERGENTE
    // ==========================================

    context.subscriptions.push(

        vscode.languages.registerHoverProvider(

            "pyespanol",

            {
                provideHover(documento, posicion) {

                    const rango = documento.getWordRangeAtPosition(
                        posicion
                    );

                    if (!rango) {
                        return;
                    }

                    const palabra = documento.getText(rango);

                    const funcion = funciones.find(
                        elemento => elemento[0] === palabra
                    );

                    if (!funcion) {
                        return;
                    }

                    const contenido = new vscode.MarkdownString();

                    contenido.appendMarkdown(
                        "### " + palabra + "\n\n"
                    );

                    contenido.appendMarkdown(
                        "**Función de PyEspañol**\n\n"
                    );

                    contenido.appendText(funcion[1]);

                    contenido.appendMarkdown(
                        "\n\n**Ejemplo:**\n\n"
                    );

                    contenido.appendCodeblock(
                        ejemplos[palabra] || palabra + "()",
                        "pyespanol"
                    );

                    return new vscode.Hover(
                        contenido,
                        rango
                    );
                }
            }
        )
    );

    // ==========================================
    // INICIAR EL ANALIZADOR
    // ==========================================

    vscode.workspace.textDocuments.forEach(
        programarAnalisis
    );
}

module.exports = { activate };