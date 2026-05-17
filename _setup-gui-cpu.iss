#define MyAppName "Rembg GUI (CPU)"
#define MyAppVersion "STABLE"
#define MyAppPublisher "danielgatis"
#define MyAppURL "https://github.com/danielgatis/rembg"
#define MyAppExeName "rembg-gui.exe"
#define MyAppId "A1B2C3D4-GUI0-CPU0-0000-000000000001"

[Setup]
AppId={#MyAppId}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\RembgGUI
DefaultGroupName=Rembg GUI
DisableProgramGroupPage=yes
OutputBaseFilename=rembg-gui-cpu-installer
Compression=lzma
SolidCompression=yes
WizardStyle=modern
OutputDir=dist
; No special privileges required
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
Source: "{#SourcePath}dist\rembg-gui-cpu\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourcePath}dist\rembg-gui-cpu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Rembg GUI (CPU)"; Filename: "{app}\{#MyAppExeName}"; Comment: "Remove image backgrounds (CPU)"
Name: "{commondesktop}\Rembg GUI"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Rembg GUI"; Flags: nowait postinstall skipifsilent
