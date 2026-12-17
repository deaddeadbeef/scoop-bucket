# OxideNES Scoop Bucket

Official [Scoop](https://scoop.sh) bucket for **OxideNES** on Windows 10/11 (`x64`).

## Install

```powershell
scoop bucket add deaddeadbeef https://github.com/deaddeadbeef/scoop-bucket
scoop install oxidenes
```

## Upgrade

```powershell
scoop update
scoop update oxidenes
```

## Features

- Installs in user space with no administrator prompt
- Adds `oxidenes` to your PATH shim
- Creates a **Start Menu -> Scoop Apps -> OxideNES** shortcut with CRT icon
- Automatically synced to the latest stable release of [`deaddeadbeef/OxideNES`](https://github.com/deaddeadbeef/OxideNES)
