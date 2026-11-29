[Setup]
AppName=StockRecette
AppVersion=1.0.0
AppPublisher=StockRecette
DefaultDirName={autopf}\StockRecette
DefaultGroupName=StockRecette
OutputDir=installer_out
OutputBaseFilename=StockRecette-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\StockRecette.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\StockRecette"; Filename: "{app}\StockRecette.exe"
Name: "{autodesktop}\StockRecette"; Filename: "{app}\StockRecette.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\StockRecette.exe"; Description: "{cm:LaunchProgram,StockRecette}"; Flags: nowait postinstall skipifsilent
