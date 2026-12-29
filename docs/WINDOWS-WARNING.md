# Windows shows a warning. Why?

The program is **not signed yet**, neither the ZIP of beta 2 nor the installer that comes with 0.3.0. A signature is a certificate that tells Windows who made a file. We plan to get a free one for open source projects. Until then Windows does not know the file and says so. That is what the warning is for, and it is right to ask.

## What you may see

**"Windows protected your PC"** (SmartScreen)
If you downloaded the file from our releases page and want to go on, click **More info**, then **Run anyway**.

**"Smart App Control blocked an app"**
Some new Windows 11 computers have Smart App Control. It blocks every program that is not signed or not widely known, and there is no button to go on. Please wait for the signed version. **Do not switch protection off for us.**

**Your virus scanner reports something**
Do not install it. [Open an issue](../../../issues/new/choose) with the name of the scanner and its message, so that we can look into it.

## How to check the file yourself

- Download it only from the [releases page](../../../releases) of this project.
- From 0.3.0 on, each release lists the SHA-256 checksum. Compare it in PowerShell:

  ```powershell
  Get-FileHash .\UpgradeYourDeck-Setup.exe
  ```

- The source code is in this repository, and `player\installer\build-installer.ps1` builds the same installer from it.

## What the installer does

It copies the program into your user folder and adds an icon. It does not need administrator rights, installs no driver and changes no Windows setting. Remove it any time in **Settings > Apps > Installed apps**.
