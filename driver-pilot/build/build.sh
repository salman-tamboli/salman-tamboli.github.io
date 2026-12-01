#!/usr/bin/env bash
# Builds dist/DriverPilot.exe (launcher) and dist/DriverPilot-Setup.exe (installer).
# Needs: mcs (mono-mcs) and makensis (nsis). On Ubuntu: sudo apt-get install mono-mcs nsis
set -euo pipefail
cd "$(dirname "$0")"
VERSION=$(sed -n "s/^\$AppVersion = '\([^']*\)'.*/\1/p" ../DriverPilot.ps1 | head -1)
mkdir -p ../dist
sed -i "s/Assembly\(File\)\?Version(\"[^\"]*\")/Assembly\1Version(\"$VERSION.0\")/" Launcher.cs
mcs -target:winexe -platform:anycpu -optimize+ -win32icon:../DriverPilot.ico \
    -r:System.Windows.Forms.dll -out:../dist/DriverPilot.exe Launcher.cs
makensis -V2 -DVERSION="$VERSION" installer.nsi
( cd ../dist && sha256sum DriverPilot-Setup.exe > DriverPilot-Setup.exe.sha256 )
echo "Built DriverPilot $VERSION:"; ls -la ../dist
