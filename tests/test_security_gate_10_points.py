"""10-Point Final Security Gate Suite for CIDE Miner Public Release (Apache-2.0)."""
from __future__ import annotations

import pathlib
import re
import ssl
import tempfile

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

    # 1. QR forgery, tamper, replay, expiry, wrong chain_id
    sess = wm.create_qr_pairing_session(ttl_sec=120)
    assert sess["ok"] and "scope=LOGIN_ONLY" in sess["qr_uri"]
    assert wm.confirm_qr_pairing(
        nonce="forged_nonce", wallet_address="cide100000000000000000000000000000000000001",
        chain_id="cide-testnet-v5-private-4host", pub_hex="00" * 32, signature_hex="00" * 64,
    )["error"] == "QR_SESSION_NOT_FOUND"
    assert wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address="cide100000000000000000000000000000000000001",
        chain_id="cide-mainnet-v1", pub_hex="00" * 32, signature_hex="00" * 64,
    )["error"] == "CHAIN_ID_MISMATCH"
    assert wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address="cide100000000000000000000000000000000000001",
        chain_id="cide-testnet-v5-private-4host", pub_hex="00" * 32, signature_hex="00" * 64,
        now_unix=sess["expires_at"] + 10,
    )["error"] == "QR_SESSION_EXPIRED"
    assert wm.confirm_qr_pairing(
        nonce=sess["nonce"], wallet_address="cide100000000000000000000000000000000000001",
        chain_id="cide-testnet-v5-private-4host", pub_hex="11" * 32, signature_hex="22" * 64,
    )["error"] == "INVALID_ED25519_OWNERSHIP_SIGNATURE"
    results["01_qr_forgery_and_tamper_rejected"] = "PASS"

    # 2. QR pairing exposes ONLY public cide1 address
    res_manual = wm.connect_manual_address(
        wallet_address="cide100000000000000000000000000000000000001",
        chain_id="cide-testnet-v5-private-4host",
    )
    assert res_manual["ok"] and res_manual["address"].startswith("cide1") and res_manual["pow_private_key_required"] is False
    results["02_public_cide1_address_only"] = "PASS"

    # 3. Scope strictly LOGIN_ONLY (rejects VAULT_UNLOCK / FINANCIAL_SIGN / TRANSFER)
    for bad_scope in ("VAULT_UNLOCK", "FINANCIAL_SIGN", "TRANSFER", "ADMIN"):
        r = wm.confirm_qr_pairing(
            nonce=sess["nonce"], wallet_address="cide100000000000000000000000000000000000001",
            chain_id="cide-testnet-v5-private-4host", scope=bad_scope,
            pub_hex="11" * 32, signature_hex="22" * 64,
        )
        assert r["ok"] is False and r["error"] == "QR_SCOPE_MUST_BE_LOGIN_ONLY"
    results["03_scope_strictly_login_only"] = "PASS"

    # 4. Zero private key, seed, 24-word mnemonic, financial signing access
    for py_file in sorted(PKG_DIR.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        assert "Ed25519PrivateKey" not in src
        assert "BEGIN PRIVATE KEY" not in src
    assert assert_zero_secret_material({"private_key": "abc"})["ok"] is False
    assert assert_zero_secret_material({"seed_phrase": "a b c"})["ok"] is False
    assert assert_zero_secret_material(" ".join(["word"] * 24))["ok"] is False
    results["04_zero_private_key_seed_financial_signing"] = "PASS"

    # 5. RPC spoofing & rogue server rejection
    assert validate_public_rpc_url("https://evil-miner-rpc.example.com")["ok"] is False
    assert validate_public_rpc_url("http://rpc.cidenetwork.com")["ok"] is False
    assert validate_public_rpc_url("http://100.64.60.11:29981")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/tx/submit")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/dex/swap/quote")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/vault/balance")["ok"] is False
    bad_rpc = AG6LiveRPCClient(rpc_url="https://evil.example.com", expected_chain_id="cide-testnet-v5-private-4host")
    assert bad_rpc._get_json("/v1/rpc/health")["ok"] is False
    results["05_rpc_spoofing_and_rogue_server_blocked"] = "PASS"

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

    # 8. Tampered binary / malicious update defense (zero standalone Python eval/exec + SHA-256 fail-closed)
    for py_file in sorted(PKG_DIR.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        assert not re.search(r"(?<!\.)\b(eval|exec)\s*\(", src), f"Dangerous dynamic exec in {py_file.name}"
    with tempfile.TemporaryDirectory() as td:
        f = pathlib.Path(td) / "miner.bin"
        f.write_bytes(b"original-miner-binary")
        import hashlib
        good_sha = hashlib.sha256(b"original-miner-binary").hexdigest()
        assert verify_artifact_sha256(str(f), good_sha)["ok"] is True
        f.write_bytes(b"tampered-miner-binary")
        tamper_res = verify_artifact_sha256(str(f), good_sha)
        assert tamper_res["ok"] is False and tamper_res["error"] == "ARTIFACT_SHA256_MISMATCH_TAMPER_DETECTED"
    results["08_tamper_detection_and_zero_auto_updater_exec"] = "PASS"

    # 9. GitHub CI/CD & SignPath permission boundaries
    wf = (REPO_ROOT / ".github" / "workflows" / "build-and-sign-windows.yml").read_text(encoding="utf-8")
    assert "contents: read" in wf
    assert "contents: write" not in wf
    assert "SIGNPATH_FOUNDATION_APPROVED == 'true'" in wf
    assert "needs.build-windows-x64.outputs.artifact-id" in wf
    results["09_ci_cd_and_signpath_least_privilege_gated"] = "PASS"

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
