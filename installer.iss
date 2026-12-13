; ==========================================================================
;  Inno Setup script -> builds installer_output\YouTubeDownloader-Setup-1.0.0.exe
;  1. Run build_exe.bat first (creates dist\YouTubeDownloader\)
;  2. Open this file in Inno Setup Compiler and press Build > Compile (Ctrl+F9)
; ==========================================================================

#define MyAppName "EasyYT"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Shajugan"
#define MyAppExeName "YouTubeDownloader.exe"

[Setup]
; Unique ID for this app (keep it the same for future versions so upgrades work)
AppId={{8F3C2A71-5B4E-4D2A-9C61-7E0B3A9D4F12}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Lets the user choose "install for me only" (no admin needed) or "for all users"
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=installer_output
OutputBaseFilename=YouTubeDownloader-Setup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\YouTubeDownloader\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent
