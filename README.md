# CIDE Miner (Standalone Open-Source Client)

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](LICENSE)

**CIDE Miner** is a standalone, non-custodial, open-source desktop PoW/PoS monitoring and mining client for CIDE Network.

- **Strictly Standalone:** Contains ONLY the desktop CIDE Miner client (`cide_miner/`). Zero private `ag1_testnet_node_product` backend code, zero Wallet/CIDE X/TRUST/AI/NFT/Token Studio code.
- **Non-Custodial by Design:** Zero access to private keys, seed phrases, 24-word mnemonics, or financial signing. Wallet QR pairing links a read-only public `cide1...` address only.
- **Restricted Public RPC:** Connects exclusively to allowlisted public CIDE Network RPC endpoints over HTTPS (TLS 1.2+).
- **Full Feature Preservation:** 60 languages, 3 themes (Dark/Light/System), Wallet QR pairing, bounded SHA-256 PoW worker, Windows Job Object CPU/RAM/thermal governor, and finalized/pending reward display.

## Code Signing Policy
See [CODE_SIGNING_POLICY.md](CODE_SIGNING_POLICY.md).  
*Status: SignPath Foundation OSS application prepared — **not yet submitted/approved; no signed release or certificate is claimed**.*

## Local Run & Test
```bash
pip install -r requirements.txt
pytest -q
python -m cide_miner.desktop_app
```
