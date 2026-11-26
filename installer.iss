; Instalador de Windows (Inno Setup 6)
#ifndef MyVersion
  #define MyVersion "1.0.0"
#endif

[Setup]
AppId={{8C3F2E4A-6B1D-4F7A-9E25-5A1C0D7B9F31}
AppName=Susurro
AppVersion={#MyVersion}
AppPublisher=Susurro
DefaultDirName={autopf}\Susurro
DefaultGroupName=Susurro
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputBaseFilename=Susurro-Setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\Susurro.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "Iniciar Susurro con Windows"; GroupDescription: "Opciones:"

[Files]
Source: "dist\Susurro\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Susurro"; Filename: "{app}\Susurro.exe"
Name: "{autodesktop}\Susurro"; Filename: "{app}\Susurro.exe"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Susurro"; ValueData: """{app}\Susurro.exe"""; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "{app}\Susurro.exe"; Description: "{cm:LaunchProgram,Susurro}"; Flags: nowait postinstall skipifsilent
