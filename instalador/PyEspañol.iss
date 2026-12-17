[Setup]
AppName=PyEspañol
AppVersion=0.6.0
AppPublisher=Yura
DefaultDirName={localappdata}\PyEspañol
DefaultGroupName=PyEspañol
OutputDir=.
OutputBaseFilename=PyEspañol-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
Uninstallable=yes
ChangesEnvironment=yes
SetupIconFile=..\recursos\icono.ico
UninstallDisplayIcon={app}\recursos\icono.ico
ChangesAssociations=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Files]
Source: "..\traductor.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pyrespañol.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\analizador.py"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pyespañol.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\pyespanol-0.6.0.vsix"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\recursos\icono.ico"; DestDir: "{app}\recursos"; Flags: ignoreversion
Source: "..\recursos\archivo-pye.ico"; DestDir: "{app}\recursos"; Flags: ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\recursos\logo.png"; DestDir: "{app}\recursos"; Flags: ignoreversion

[Icons]
Name: "{group}\PyEspañol"; Filename: "{app}\pyespañol.bat"; IconFilename: "{app}\recursos\icono.ico"
Name: "{group}\Desinstalar PyEspañol"; Filename: "{uninstallexe}"
Name: "{group}\Documentación"; Filename: "{app}\README.md"

[Run]
Filename: "{cmd}"; \
    Parameters: "/C where code.cmd >nul 2>&1 && code.cmd --install-extension ""{app}\pyespanol-0.6.0.vsix"" --force"; \
    Flags: runhidden waituntilterminated; \
    StatusMsg: "Instalando la extensión de PyEspañol para Visual Studio Code..."

[UninstallRun]
Filename: "{cmd}"; \
    Parameters: "/C where code.cmd >nul 2>&1 && code.cmd --uninstall-extension yura.pyespanol"; \
    Flags: runhidden waituntilterminated

[UninstallDelete]
Type: filesandordirs; Name: "{app}\__pycache__"
Type: dirifempty; Name: "{app}"

[Registry]
Root: HKCU; Subkey: "Software\Classes\.pye\OpenWithProgids"; ValueType: string; ValueName: "PyEspanol.Archivo"; ValueData: ""; Flags: uninsdeletevalue
Root: HKCU; Subkey: "Software\Classes\PyEspanol.Archivo"; ValueType: string; ValueData: "Archivo de PyEspañol"; Flags: uninsdeletekey
Root: HKCU; Subkey: "Software\Classes\PyEspanol.Archivo\DefaultIcon"; ValueType: string; ValueData: "{app}\recursos\archivo-pye.ico,0"
Root: HKCU; Subkey: "Software\Classes\PyEspanol.Archivo\shell\open\command"; ValueType: string; ValueData: """{cmd}"" /C """"{app}\pyespañol.bat"" ""%1"" ejecutar"""

[Code]
function InitializeSetup(): Boolean;
var
  CodigoSalida: Integer;
begin
  Result := False;

  if Exec(
    'python.exe',
    '-c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)"',
    '',
    SW_HIDE,
    ewWaitUntilTerminated,
    CodigoSalida
  ) then
  begin
    if CodigoSalida = 0 then
    begin
      Result := True;
      Exit;
    end;
  end;

  MsgBox(
    'PyEspañol requiere Python 3.10 o superior disponible en el PATH.' + #13#10 +
    'Descarga Python desde python.org y activa la opción Add Python to PATH.',
    mbError,
    MB_OK
  );
end;
procedure CurStepChanged(CurStep: TSetupStep);
var
  RutaActual: string;
  RutaPrograma: string;
begin
  if CurStep = ssPostInstall then
  begin
    RutaPrograma := ExpandConstant('{app}');

    if not RegQueryStringValue(
      HKEY_CURRENT_USER,
      'Environment',
      'Path',
      RutaActual
    ) then
      RutaActual := '';

    if Pos(
      ';' + Uppercase(RutaPrograma) + ';',
      ';' + Uppercase(RutaActual) + ';'
    ) = 0 then
    begin
      if RutaActual <> '' then
        RutaActual := RutaActual + ';';

      RutaActual := RutaActual + RutaPrograma;

      RegWriteExpandStringValue(
        HKEY_CURRENT_USER,
        'Environment',
        'Path',
        RutaActual
      );
    end;
  end;
end;
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  RutaActual: string;
  RutaPrograma: string;
  Posicion: Integer;
begin
  if CurUninstallStep = usUninstall then
  begin
    RutaPrograma := ExpandConstant('{app}');

    if RegQueryStringValue(
      HKEY_CURRENT_USER,
      'Environment',
      'Path',
      RutaActual
    ) then
    begin
      RutaActual := ';' + RutaActual + ';';

      Posicion := Pos(
        ';' + Uppercase(RutaPrograma) + ';',
        Uppercase(RutaActual)
      );

      if Posicion > 0 then
      begin
        Delete(
          RutaActual,
          Posicion,
          Length(RutaPrograma) + 1
        );

        RutaActual := Copy(
          RutaActual,
          2,
          Length(RutaActual) - 2
        );

        RegWriteExpandStringValue(
          HKEY_CURRENT_USER,
          'Environment',
          'Path',
          RutaActual
        );
      end;
    end;
  end;
end;