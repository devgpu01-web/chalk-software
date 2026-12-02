[Setup]
AppName=Chalk
AppVersion=1.0
DefaultDirName={localappdata}\Chalk
DefaultGroupName=Chalk
OutputDir=installer_output
OutputBaseFilename=Chalk_Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest

[Files]
; Packs everything PyInstaller built inside dist\Chalk
Source: "dist\Chalk\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autodesktop}\Chalk"; Filename: "{app}\Chalk.exe"
Name: "{group}\Chalk"; Filename: "{app}\Chalk.exe"
Name: "{group}\Uninstall Chalk"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\Chalk.exe"; Description: "Launch Chalk"; Flags: nowait postinstall skipifsilent