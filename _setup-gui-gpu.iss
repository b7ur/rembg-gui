#define MyAppName "Rembg GUI (GPU)"
#define MyAppVersion "STABLE"
#define MyAppPublisher "danielgatis"
#define MyAppURL "https://github.com/danielgatis/rembg"
#define MyAppExeName "rembg-gui.exe"
#define MyAppId "A1B2C3D4-GUI0-GPU0-0000-000000000002"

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
OutputBaseFilename=rembg-gui-gpu-installer
Compression=lzma
SolidCompression=yes
WizardStyle=modern
OutputDir=dist
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "chinesesimplified"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Files]
Source: "{#SourcePath}dist\rembg-gui-gpu\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#SourcePath}dist\rembg-gui-gpu\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Rembg GUI (GPU)"; Filename: "{app}\{#MyAppExeName}"; Comment: "Remove image backgrounds (NVIDIA/AMD GPU)"
Name: "{commondesktop}\Rembg GUI (GPU)"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Tasks]
Name: desktopicon; Description: "Create a &desktop shortcut"; GroupDescription: "Additional icons:"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Rembg GUI"; Flags: nowait postinstall skipifsilent
