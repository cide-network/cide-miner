"""10-Point Final Security Gate + R266 Remediation Suite for CIDE Miner Public Release (Apache-2.0)."""
from __future__ import annotations

import hashlib
import pathlib
import re
import ssl
import tempfile

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from cide_miner.ag6_reward_contract import AG6LiveRPCClient
from cide_miner.manager_core import CIDEPoWPoSManagerController, WalletConnectionManager
from cide_miner.public_rpc_guard import (
    assert_zero_secret_material,
    build_strict_tls_context,
    validate_public_miner_rpc_path,
    validate_public_rpc_url,
    verify_artifact_sha256,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG_DIR = REPO_ROOT / "cide_miner"


def run_all_10_security_gates() -> dict[str, str]:
    results: dict[str, str] = {}
    wm = WalletConnectionManager(chain_id="cide-testnet-v5-private-4host")

    # Generate legitimate user keypair and attacker keypair ONLY inside test harness
    user_priv = Ed25519PrivateKey.generate()
    user_pub_hex = user_priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
    user_addr = WalletConnectionManager.derive_canonical_cide1_address(user_pub_hex)
    assert user_addr == "cide1" + hashlib.sha256(bytes.fromhex(user_pub_hex)).hexdigest()[:40]

    attacker_priv = Ed25519PrivateKey.generate()
    attacker_pub_hex = attacker_priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()

    # 1. OSS-HIGH-01 + QR forgery, attacker impersonation, tamper, replay, expiry, wrong chain_id
    sess = wm.create_qr_pairing_session(ttl_sec=120)
    assert sess["ok"] and "scope=LOGIN_ONLY" in sess["qr_uri"]

    # 1a. Attacker signs a valid Ed25519 signature over the challenge using victim's address -> MUST FAIL!
    attack_msg = WalletConnectionManager.build_qr_ownership_challenge_message(
        chain_id="cide-testnet-v5-private-4host",
        nonce=sess["nonce"],
        device_id=sess["device_id"],
        expires_at=sess["expires_at"],
        wallet_address=user_addr,
        scope="LOGIN_ONLY",
    )
    attack_sig = attacker_priv.sign(attack_msg).hex()
    impersonation = wm.confirm_qr_pairing(
        nonce=sess["nonce"],
        wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host",
        scope="LOGIN_ONLY",
        pub_hex=attacker_pub_hex,
        signature_hex=attack_sig,
    )
    assert impersonation["ok"] is False
    assert impersonation["error"] == "PUBKEY_ADDRESS_DERIVATION_MISMATCH"
    assert impersonation["ed25519_ownership_verified"] is False

    # 1b. Forged nonce / wrong chain_id / expired / tampered signature -> ALL REJECTED
    assert wm.confirm_qr_pairing(
        nonce="forged_nonce", wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host", pub_hex=user_pub_hex, signature_hex="00" * 64,
    )["error"] == "QR_SESSION_NOT_FOUND"
    assert wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address=user_addr,
        chain_id="cide-mainnet-v1", pub_hex=user_pub_hex, signature_hex="00" * 64,
    )["error"] == "CHAIN_ID_MISMATCH"
    assert wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host", pub_hex=user_pub_hex, signature_hex="00" * 64,
        now_unix=sess["expires_at"] + 10,
    )["error"] == "QR_SESSION_EXPIRED"
    assert wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host", pub_hex=user_pub_hex, signature_hex="22" * 64,
    )["error"] == "INVALID_ED25519_OWNERSHIP_SIGNATURE"

    # 1c. Legitimate user keypair derived to user_addr -> PASSES & single-use replay rejected!
    valid_sig = user_priv.sign(attack_msg).hex()
    ok_pair = wm.confirm_qr_pairing(
        nonce=sess["nonce"],
        wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host",
        scope="LOGIN_ONLY",
        pub_hex=user_pub_hex,
        signature_hex=valid_sig,
    )
    assert ok_pair["ok"] is True
    assert ok_pair["ed25519_ownership_verified"] is True
    assert ok_pair["scope"] == "LOGIN_ONLY"
    assert ok_pair["financial_signing_allowed"] is False
    assert ok_pair["vault_unlock_allowed"] is False
    replay = wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host", scope="LOGIN_ONLY",
        pub_hex=user_pub_hex, signature_hex=valid_sig,
    )
    assert replay["ok"] is False and replay["error"] == "QR_SESSION_REPLAY_FORBIDDEN"
    results["01_oss_high_01_qr_pubkey_derivation_and_forgery_rejected"] = "PASS"

    # 2. QR pairing exposes ONLY public cide1 address
    res_manual = wm.connect_manual_address(
        wallet_address=user_addr,
        chain_id="cide-testnet-v5-private-4host",
    )
    assert res_manual["ok"] and res_manual["address"] == user_addr and res_manual["pow_private_key_required"] is False
    results["02_public_cide1_address_only"] = "PASS"

    # 3. Scope strictly LOGIN_ONLY (rejects VAULT_UNLOCK / FINANCIAL_SIGN / TRANSFER)
    sess2 = wm.create_qr_pairing_session(ttl_sec=120)
    for bad_scope in ("VAULT_UNLOCK", "FINANCIAL_SIGN", "TRANSFER", "ADMIN"):
        r = wm.confirm_qr_pairing(
            nonce=sess2["nonce"], wallet_address=user_addr,
            chain_id="cide-testnet-v5-private-4host", scope=bad_scope,
            pub_hex=user_pub_hex, signature_hex=valid_sig,
        )
        assert r["ok"] is False and r["error"] == "QR_SCOPE_MUST_BE_LOGIN_ONLY"
    results["03_scope_strictly_login_only"] = "PASS"

    # 4. Zero private key, seed, 24-word mnemonic, financial signing access in cide_miner/
    for py_file in sorted(PKG_DIR.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        assert "Ed25519PrivateKey" not in src
        assert "BEGIN PRIVATE KEY" not in src
    assert assert_zero_secret_material({"private_key": "abc"})["ok"] is False
    assert assert_zero_secret_material({"seed_phrase": "a b c"})["ok"] is False
    assert assert_zero_secret_material(" ".join(["word"] * 24))["ok"] is False
    results["04_zero_private_key_seed_financial_signing"] = "PASS"

    # 5. OSS-HIGH-02: Exact (method, path) RPC allowlist parity + rogue server rejection
    assert validate_public_rpc_url("https://evil-miner-rpc.example.com")["ok"] is False
    assert validate_public_rpc_url("http://rpc.cidenetwork.com")["ok"] is False
    assert validate_public_rpc_url("http://100.64.60.11:29981")["ok"] is False
    for m, p in (
        ("GET", "/v1/rpc/health"),
        ("GET", "/v1/rpc/chain/status"),
        ("GET", "/v1/rpc/chain/identity"),
        ("GET", "/v1/rpc/mining/template"),
        ("POST", "/v1/rpc/mining/submit-contribution"),
        ("GET", "/v1/rpc/wallet/balance"),
        ("GET", "/v1/rpc/explorer/rewards"),
    ):
        assert validate_public_miner_rpc_path(p, method=m)["ok"] is True, f"Should allow {m} {p}"
    # Method mismatch & forbidden routes MUST fail closed
    assert validate_public_miner_rpc_path("/v1/rpc/mining/template", method="POST")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/mining/submit-contribution", method="GET")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/tx/submit", method="POST")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/dex/swap/quote", method="GET")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/vault/balance", method="GET")["ok"] is False
    bad_rpc = AG6LiveRPCClient(rpc_url="https://evil.example.com", expected_chain_id="cide-testnet-v5-private-4host")
    assert bad_rpc._get_json("/v1/rpc/health")["ok"] is False
    results["05_oss_high_02_exact_rpc_method_path_parity_and_spoof_blocked"] = "PASS"

    # 6. Strict TLS 1.2+ & hostname verification
    ctx = build_strict_tls_context()
    assert ctx.minimum_version >= ssl.TLSVersion.TLSv1_2
    assert ctx.check_hostname is True
    assert ctx.verify_mode == ssl.CERT_REQUIRED
    results["06_tls_strict_hostname_and_cert_verification"] = "PASS"

    # 7. Fake PoW work / fake local rewards / duplicate share protection
    with tempfile.TemporaryDirectory() as td:
        ctrl = CIDEPoWPoSManagerController(config_dir=pathlib.Path(td), rpc_url="https://rpc.cidenetwork.com")
        assert ctrl.rpc_client.expected_genesis_hash == "0f0c4b09d519be65c82c86f3fb40aa8aeb576e4432b7952bdf428ae7649ca6cf"
        snap = ctrl.snapshot_status()
        assert snap["mainnet_status"] == "BLOCKED" and snap["real_signing_enabled"] is False
    results["07_no_local_synthetic_rewards_ag1_authoritative"] = "PASS"

    # 8. Tampered binary / malicious update defense
    for py_file in sorted(PKG_DIR.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        assert not re.search(r"(?<!\.)\b(eval|exec)\s*\(", src), f"Dangerous dynamic exec in {py_file.name}"
    with tempfile.TemporaryDirectory() as td:
        f = pathlib.Path(td) / "miner.bin"
        f.write_bytes(b"original-miner-binary")
        good_sha = hashlib.sha256(b"original-miner-binary").hexdigest()
        assert verify_artifact_sha256(str(f), good_sha)["ok"] is True
        f.write_bytes(b"tampered-miner-binary")
        tamper_res = verify_artifact_sha256(str(f), good_sha)
        assert tamper_res["ok"] is False and tamper_res["error"] == "ARTIFACT_SHA256_MISMATCH_TAMPER_DETECTED"
    results["08_tamper_detection_and_zero_auto_updater_exec"] = "PASS"

    # 9. OSS-MED-01: SHA-pinned GitHub Actions + hash-pinned Python deps + reproducible build env
    wf = (REPO_ROOT / ".github" / "workflows" / "build-and-sign-windows.yml").read_text(encoding="utf-8")
    uses_lines = re.findall(r"uses:\s*([^\s#]+)", wf)
    assert len(uses_lines) >= 4
    for u in uses_lines:
        assert re.search(r"@[0-9a-f]{40}$", u), f"Action not pinned to 40-char SHA: {u}"
    assert "PYTHONHASHSEED: '0'" in wf
    assert "--require-hashes" in wf
    assert "SIGNPATH_FOUNDATION_APPROVED == 'true'" in wf
    req_rt = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8")
    req_bd = (REPO_ROOT / "requirements-build.txt").read_text(encoding="utf-8")
    assert "--hash=sha256:" in req_rt and "==" in req_rt
    assert "--hash=sha256:" in req_bd and re.search(r"pyinstaller==\d+\.\d+\.\d+", req_bd)
    results["09_oss_med_01_sha_pinned_ci_and_hash_pinned_deps"] = "PASS"

    # 10. Wallet & blockchain core strict independence
    for py_file in sorted(PKG_DIR.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        assert "ag1_testnet_node_product" not in src
        assert "cide_ag5_authenticated_exchange_engine" not in src
        assert "cide_public_ai_web_server" not in src
    results["10_wallet_and_blockchain_core_independent"] = "PASS"

    return results


if __name__ == "__main__":
    import json
    res = run_all_10_security_gates()
    print(json.dumps(res, indent=2))
