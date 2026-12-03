# Code Signing Policy — CIDE Miner (Standalone Open-Source Client)

> **Current Status:** `APPLICATION_PENDING — NOT YET APPROVED / NO CERTIFICATE ISSUED`  
> No signed release or Authenticode certificate is claimed until formal SignPath Foundation approval is granted.

## Code Signing Attribution (Upon SignPath Foundation Approval)
Free code signing provided by [SignPath.io](https://signpath.io/), certificate by [SignPath Foundation](https://signpath.org/).

## Scope of Signed Artifacts
Only the standalone, open-source **CIDE Miner** desktop client (`cide-miner-windows-x64.exe` and accompanying SHA-256 checksums) built directly from this public repository (`https://github.com/cide-network/cide-miner`) under the **Apache License 2.0** is in scope.

Explicitly **OUT OF SCOPE** (closed/private and not part of this repository):
- CIDE Network validator/node backend (`ag1_testnet_node_product`)
- CIDE Wallet, CIDE X Exchange, CIDE TRUST, CIDE AI, NFT Marketplace, and Token Studio

## Team Roles & Separation of Duties
- **Committers & Reviewers:** Project maintainers listed in the public GitHub repository; pull requests require review before merging to `main`.
- **Release Approvers:** Designated release approvers who independently verify tagged release builds before approving any SignPath signing request.
- **Build Environment:** Public GitHub Actions (`windows-latest`) building reproducibly from tagged commits in this repository with automated secret scanning, private-dependency checks, and unit tests.

## Privacy & Non-Custodial Security Guarantee
This program will **not** transfer any information to other networked systems unless specifically requested by the user or required for CIDE Network public mining/RPC operation (`https://rpc.cidenetwork.com`, `https://cidenetwork.com:8443/rpc`).

- **Zero Private Key / Seed Access:** CIDE Miner NEVER requests, generates, stores, imports, exports, or transmits private keys, seed phrases, 24-word mnemonics, passwords, or financial transaction signatures.
- **Wallet QR Pairing:** Read-only public address (`cide1...`) linking only.
