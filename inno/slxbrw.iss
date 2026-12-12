; ---------------------------------------------------------------------------
;  Slexion Browser - Inno Setup script
;
;  Build:
;    iscc /DBuildRoot="<dir with the built browser>" slxbrw.iss
;
;  BuildRoot defaults to the local build output used while developing.
;  Everything else is relative to this script, so the repository can be
;  compiled from any location.
; ---------------------------------------------------------------------------

#define MyAppName "Slexion Browser"
#define MyAppVersion "1.2"
#define MyAppPublisher "Slexion"
#define MyAppURL "https://www.slexion.com/"
#define MyAppExeName "SlexionBrowser.exe"
#expr EmitLanguagesSection

; Directory that holds the built browser (SlexionBrowser.exe + resources).
#ifndef BuildRoot
  #define BuildRoot "D:\Project\VisualStudio\SlexionBrowser\SlexionBrowser\bin\x64\Release"
#endif

; Where the generated setup file is written.
#ifndef OutputRoot
  #define OutputRoot "."
#endif

[Setup]
; NOTE: The value of AppId uniquely identifies this application. Do not use the same AppId value in installers for other applications.
; (To generate a new GUID, click Tools | Generate GUID inside the IDE.)
AppId={{FBA6F143-8DE4-48D9-9F0C-C0588058A982}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
;AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={pf}\Slexion\SlexionBrowser
UninstallDisplayIcon={app}\{#MyAppExeName}
; "ArchitecturesAllowed=x64compatible" specifies that Setup cannot run
; on anything but x64 and Windows 11 on Arm.
ArchitecturesAllowed=x64compatible
; "ArchitecturesInstallIn64BitMode=x64compatible" requests that the
; install be done in "64-bit mode" on x64 or Windows 11 on Arm,
; meaning it should use the native 64-bit Program Files directory and
; the 64-bit view of the registry.
ArchitecturesInstallIn64BitMode=x64compatible
; Uncomment the following line to use a 64-bit installer.
;SetupArchitecture=x64
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
; LicenseFile / InfoBeforeFile / InfoAfterFile point at files produced by the
; Chromium build; they are not part of this repository. Put them next to the
; script and re-enable the lines below.
;LicenseFile=..\LICENSE.chromium
;InfoBeforeFile=..\README.chromium.txt
;InfoAfterFile=..\ThirdPartyNotices.txt
; Uncomment the following line to run in non administrative install mode (install for current user only).
;PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir={#OutputRoot}
OutputBaseFilename=SlxBrw64Setup
SetupIconFile=..\installer\app.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern dynamic windows11

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#BuildRoot}\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#BuildRoot}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; NOTE: Don't use "Flags: ignoreversion" on any shared system files

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
