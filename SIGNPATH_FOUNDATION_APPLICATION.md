# SignPath Foundation Open Source Code Signing Application — CIDE Miner

> **STATUS: READY FOR SUBMISSION — NOT YET APPROVED, NO CERTIFICATE ISSUED (`FAKE_PASS=FORBIDDEN`)**

## 1. Project Information
- **Project Name:** CIDE Miner
- **Public GitHub Repository:** `https://github.com/cide-network/cide-miner`
- **OSI-Approved License:** Apache License 2.0 (`https://github.com/cide-network/cide-miner/blob/main/LICENSE`)
- **Code Signing & Privacy Policy URL:** `https://github.com/cide-network/cide-miner/blob/main/CODE_SIGNING_POLICY.md`
- **Third-Party License Audit URL:** `https://github.com/cide-network/cide-miner/blob/main/THIRD_PARTY_LICENSES.md`
- **Build System:** Public GitHub Actions (`https://github.com/cide-network/cide-miner/blob/main/.github/workflows/build-and-sign-windows.yml`)
- **Artifact to Sign:** `cide-miner-windows-x64.exe` (PySide6 standalone desktop client)

## 2. Project Description & Scope Boundary
CIDE Miner is a standalone, non-custodial, open-source desktop client (Apache-2.0) that allows users to monitor CIDE Network status, link a read-only public `cide1...` address via Wallet QR pairing (`LOGIN_ONLY`), configure CPU/RAM/thermal limits via Windows Job Objects, and submit bounded SHA-256 PoW mining proofs to strictly allowlisted public CIDE Network RPC endpoints over TLS 1.2+.

- **Non-Custodial Guarantee:** CIDE Miner has ZERO access to private keys, seed phrases, 24-word mnemonics, or financial transaction signing.
- **Strictly Standalone:** All private CIDE Network validator/node backend code (`ag1_testnet_node_product`), Wallet, CIDE X Exchange, TRUST, AI, NFT, and Token Studio remain completely separate and closed.

## 3. Verified Public CI Build & Independent Acceptance Evidence (`MCP2_R270`)
- **Verified Commit:** `29ed3dae0c92e8ae2899c38af3e791e935f983f0` (`29ed3da`)
- **GitHub Actions Run:** `https://github.com/cide-network/cide-miner/actions/runs/47218028899` (`audit-and-test`: `success`, `build-windows-x64`: `success`, `signpath-sign`: `skipped` pending approval)
- **Unsigned CI Artifact:** `cide-miner-windows-x64-unsigned` (Artifact ID `15780183938`, ZIP `61,966,476` bytes, ZIP SHA-256 `5e8086d9f8774ccf931685a49929aab05e93e184fcf7e7f1010bea47efea12fc`)
- **Unsigned EXE:** `cide-miner-windows-x64.exe` (`62,326,180` bytes, SHA-256 `999599f6516fcfbb3d616d97767ac05425fb67fa72edc89e9cb763b77902a5dc`, Authenticode `NotSigned`)
- **Independent Acceptance:** `MCP2_R270` (`CIDE_MINER_CI_ARTIFACT_INDEPENDENT_ACCEPTANCE` — clean Windows launch verified, public distribution remains locked pending SignPath Foundation approval).

## 4. SignPath Foundation Requirements Verification
- [x] Pure OSI-approved Open Source license (`Apache-2.0`) with zero commercial dual-licensing.
- [x] All direct and transitive dependencies audited, hash-pinned (`--require-hashes`), and OSI-compatible (`THIRD_PARTY_LICENSES.md`).
- [x] Public Code Signing Policy & Privacy Statement (`CODE_SIGNING_POLICY.md`).
- [x] Automated secret scan, private-code boundary check, and 10-point security gate tests passing in public GitHub Actions.
- [x] Publisher identity acknowledged as **SignPath Foundation** (free OSS EV Authenticode).
- [ ] **External Approval Required:** SignPath Foundation review & certificate issuance (`signpath-sign` workflow job and `cidenetwork.com` download lock remain disabled until approved).
