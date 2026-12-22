# Scene Relay 1.0

A Windows x64 desktop utility for comparing saved VaM scenes, resolving VAR dependencies and preparing verified transfer folders. The finished EXE includes the reader, fonts and interface. It uses the installed Edge WebView2 runtime and .NET Framework.

## Download

[Download Scene Relay for Windows x64](https://github.com/Awab8/scene-relay/releases/latest) from Releases. The executable is unsigned.

## Using Relay

Open Scene Relay.exe. On first use choose **Manage libraries → Add library** and select your VaM installation folder. Add a second library to compare them. F5 rescans the library. Ctrl+F focuses search.

- **Scene map** checks a save or bundled scene against the selected installation. Hover over a package to highlight its relationships. Click it for its direct request paths, requiring packages and version resolution. Use List for larger scenes.
- **Review copy kit** creates a fresh folder outside the libraries after you select a destination. It copies the loose scene and preview, if available, plus missing source VARs. It verifies copied bytes with SHA-256. Read Transfer notes.txt before manually using any files. No package or plugin is run. Never install a script you do not trust.
- **Compare** pairs entities by ID and groups coordinate or color changes together. Changed counts describe saved settings. They do not indicate visual changes. The table and export are limited to 4,000 rows.
- **Packages** lists active package IDs. Select one and choose Verify archive for CRC, manifest, literal reference and checksum checks. Findings includes naming problems, missing direct declarations on disk, malformed manifests and duplicate IDs. Check duplicates reads same-size files to compare SHA-256 values, and can compare folders to archives up to 256 MiB unpacked.

## Limits

The dependency graph uses literal scene references and direct dependencies in the selected installed manifests. It follows available matches recursively and deduplicates identical package IDs. Exact versions are pinned. Latest and minimum versions prefer the target. Missing manifests, dynamically generated paths, disabled packages, unresolved aliases and external files can affect the result. Presence does not prove byte identity, plugin safety or a successful scene load. This tool does not repair, remove, install or redistribute packages. Keep staged files private and respect content permissions.

Data and runtime files are stored in %LOCALAPPDATA%\SceneRelay. Removing this folder with the app closed resets settings and cache. The app has no network API, server or background monitor. The reader and UI communicate through standard input and output.

## Rebuild on Windows x64

Use Python 3.14, Windows .NET Framework 4.8 with its C# compiler and Microsoft Edge WebView2 Runtime. From the source directory run these PowerShell commands.

~~~powershell
python dependencies.py
python -m unittest discover -s . -p "test_*.py"
python build.py
~~~

The first command fetches the pinned official Python embed and WebView2 SDK archives over HTTPS and validates their SHA-256 digests. Only this setup command requires network access. The build writes to the sibling outputs directory. Relay.ico is included and icon.ps1 regenerates it if desired.

Host.cs is the native shell. relay.py owns the read-only planning and copy logic. varindex.py, scenecompare.py and verifyvar.py implement their respective checks. ui.html and ui.js form the local UI. The source archive excludes your library index, packages and saves.

## Components


The distribution includes CPython 3.14.5 x64, Microsoft.Web.WebView2 SDK 1.0.3650.58 components, variable Inter and Manrope Latin fonts. License files and WebView2 notices are present in the expanded runtime. The accompanying font license files also ship with the source.
