# Third-Party Dependencies & OSI License Audit — CIDE Miner

All runtime and build dependencies of CIDE Miner (including transitive Windows dependencies pinned by SHA-256 in `requirements.txt` and `requirements-build.txt`) have been audited for **SignPath Foundation Open Source** compatibility (pure OSI-approved licenses, zero proprietary or commercial dual-licensed dependencies).

| Package | Role | License | OSI-Approved | SignPath Compatible |
| :--- | :--- | :--- | :---: | :---: |
| `Python` (3.11+) | Runtime & Stdlib | PSF-2.0 | Yes | Yes |
| `PySide6` / `PySide6-Essentials` / `PySide6-Addons` / `shiboken6` | Qt6 Desktop GUI (dynamically linked) | LGPL-3.0-only | Yes | Yes |
| `Pillow` | Logo & QR PNG rendering | MIT-CMU | Yes | Yes |
| `qrcode` | ISO/IEC 18004 QR generation | BSD-3-Clause | Yes | Yes |
| `colorama` | Transitive Windows dependency of `qrcode` & `pytest` | BSD-3-Clause | Yes | Yes |
| `cryptography` | Public-key verification only (`Ed25519PublicKey`) | Apache-2.0 OR BSD-3-Clause | Yes | Yes |
| `cffi` | Transitive dependency of `cryptography` | MIT | Yes | Yes |
| `pycparser` | Transitive dependency of `cffi` | BSD-3-Clause | Yes | Yes |
| `PyInstaller` / `pyinstaller-hooks-contrib` | Windows x64 executable packager (build-time only) | GPL-2.0-or-later with Bootloader Exception | Yes | Yes |
| `pytest` / `pluggy` / `iniconfig` / `packaging` / `pygments` | Automated unit test runner (dev/CI only) | MIT / BSD-2-Clause / Apache-2.0 | Yes | Yes |

## Private Dependency Audit
- `ag1_testnet_node_product`: **REMOVED (0 references)**
- Proprietary CIDE Network / Wallet / CIDE X / TRUST / AI / NFT / Token Studio code: **0 files / 0 imports**
- Commercial or dual-licensed components: **0**
