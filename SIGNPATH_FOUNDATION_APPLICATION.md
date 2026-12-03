# SignPath Foundation Open Source Code Signing Application — CIDE Miner

> **STATUS: DRAFT / READY FOR SUBMISSION — NOT SUBMITTED, NOT APPROVED, NO CERTIFICATE ISSUED (`FAKE_PASS=FORBIDDEN`)**

## 1. Project Information
- **Project Name:** CIDE Miner (Standalone Desktop PoW/PoS Client)
- **Repository (Public GitHub — to be published by Owner):** `https://github.com/<OWNER_ORG>/cide-miner`
- **OSI-Approved License:** Apache License 2.0 (`LICENSE`)
- **Code Signing Policy URL:** `https://github.com/<OWNER_ORG>/cide-miner/blob/main/CODE_SIGNING_POLICY.md`
- **Build System:** Public GitHub Actions (`.github/workflows/build-and-sign-windows.yml`)
- **Artifact to Sign:** `cide-miner-windows-x64.exe` (PySide6 standalone desktop client)

## 2. Project Description & Scope Boundary
CIDE Miner is a standalone, non-custodial, open-source desktop client (Apache-2.0) that allows users to monitor CIDE Network status, link a read-only public `cide1...` address via Wallet QR pairing, configure CPU/RAM/thermal limits via Windows Job Objects, and submit bounded SHA-256 PoW mining proofs to restricted public CIDE Network RPC endpoints.

- **Non-Custodial Guarantee:** CIDE Miner has ZERO access to private keys, seed phrases, 24-word mnemonics, or financial transaction signing.
- **Strictly Standalone:** All private CIDE Network validator/node backend code (`ag1_testnet_node_product`), Wallet, CIDE X Exchange, TRUST, AI, NFT, and Token Studio remain completely separate and closed.

## 3. SignPath Foundation Requirements Verification
- [x] Pure OSI-approved Open Source license (`Apache-2.0`) with zero commercial dual-licensing.
- [x] All third-party dependencies audited and OSI-compatible (`THIRD_PARTY_LICENSES.md`).
- [x] Public Code Signing Policy & Privacy Statement (`CODE_SIGNING_POLICY.md`).
- [x] Automated secret scan & private-code boundary check in CI (`.github/workflows/build-and-sign-windows.yml`).
- [x] Publisher identity acknowledged as **SignPath Foundation** (free OSS EV Authenticode).
- [ ] **Owner Action Required:** Create public GitHub repository, push this standalone repo, publish initial unsigned baseline GitHub Release, and submit application at `https://about.signpath.io/product/open-source`.
- [ ] **External Approval Required:** SignPath Foundation review & certificate issuance (signing step remains disabled in CI until approved).
