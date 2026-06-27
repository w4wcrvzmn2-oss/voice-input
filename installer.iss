[Setup]
AppName=Voice Input
AppVersion=1.0.0
AppPublisher=GLM
AppPublisherURL=https://github.com/
DefaultDirName={autopf}\VoiceInput
DefaultGroupName=Voice Input
OutputBaseFilename=VoiceInput_Setup_1.0.0
OutputDir=installer_out
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\VoiceInput.exe
SetupIconFile=

[Languages]
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: desktop;    Description: "Ярлык на рабочем столе";          GroupDescription: "Ярлыки:"
Name: startup;    Description: "Запускать при старте Windows";     GroupDescription: "Автозапуск:"

[Files]
Source: "dist\VoiceInput\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs

[Icons]
Name: "{group}\Voice Input";              Filename: "{app}\VoiceInput.exe"
Name: "{group}\Удалить Voice Input";      Filename: "{uninstallexe}"
Name: "{userdesktop}\Voice Input";        Filename: "{app}\VoiceInput.exe"; Tasks: desktop
Name: "{userstartup}\Voice Input";        Filename: "{app}\VoiceInput.exe"; Tasks: startup

[Run]
Filename: "{app}\VoiceInput.exe"; Description: "Запустить Voice Input"; Flags: nowait postinstall skipifsilent
