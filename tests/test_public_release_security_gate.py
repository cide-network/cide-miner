"""CIDE Miner Public Release Final Security Gate (10-Point Verification Suite).

Tests all 10 mandatory pre-publication security gates:
1. QR spoofing & QR substitution attacks (replay, expiry, wrong chain, tampered signature, tampered address, missing proof).
2. QR pairing yields strictly public `cide1` address only (rejects non-cide1, raw 64/128-hex keys, mnemonics).
3. Strictly `LOGIN_ONLY` scope (rejects TRANSFER/VAULT/ADMIN; transfer_authority=False, vault_authority=False, financial_signing_allowed=False).
4. Impossibility of private key, seed, 24-word mnemonic, and financial signing access.
5. RPC URL hijacking & rogue server attacks (evil host, user:pass@, mainnet, http://, non-standard port).
6. TLS 1.2+ + hostname verification + CERT_REQUIRED enforcement.
7. Fake PoW work, fake reward & duplicate share rejection (client cannot self-credit; AG6/AG1 quorum & unique (height, block_hash) replay lock).
8. Malicious update & tampered Miner binary protection (zero auto-updater / eval / exec; fail-closed SHA-256 tamper rejection).
9. GitHub CI/CD & SignPath authorization boundaries (least-privilege read-only default, tag + approval + protected environment gate).
10. Wallet & blockchain core independence (zero private AG1 / Wallet / DEX / Trust / AI / NFT / Token Studio imports).
"""
from __future__ import annotations

import pathlib
import re
import ssl
import tempfile
import unittest

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from cide_miner.ag6_reward_contract import AG6CanonicalRewardLedger
from cide_miner.manager_core import WalletConnectionManager
from cide_miner.pow_host_guard import BoundedRealPoWMiner
from cide_miner.public_rpc_guard import (
    assert_zero_secret_material,
    build_strict_tls_context,
    validate_public_miner_rpc_path,
    validate_public_rpc_url,
    verify_artifact_sha256,
)

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
PKG_DIR = REPO_ROOT / "cide_miner"
WORKFLOW_PATH = REPO_ROOT / ".github" / "workflows" / "build-and-sign-windows.yml"
VALID_CIDE_ADDR = "cide1minerpublicsecuritygate000000000001"
ALT_CIDE_ADDR = "cide1minerpublicsecuritygate000000000002"


def _sign_qr_challenge(
    priv: Ed25519PrivateKey,
    *,
    chain_id: str,
    nonce: str,
    device_id: str,
    expires_at: int,
    wallet_address: str,
    scope: str = "LOGIN_ONLY",
) -> tuple[str, str]:
    pub_hex = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
    msg = WalletConnectionManager.build_qr_ownership_challenge_message(
        chain_id=chain_id,
        nonce=nonce,
        device_id=device_id,
        expires_at=expires_at,
        wallet_address=wallet_address,
        scope=scope,
    )
    sig_hex = priv.sign(msg).hex()
    return pub_hex, sig_hex


class TestPublicReleaseFinalSecurityGate(unittest.TestCase):
    def test_01_qr_spoofing_and_substitution_attacks_rejected(self) -> None:
        mgr = WalletConnectionManager()
        sess = mgr.create_qr_pairing_session(ttl_sec=120)
        self.assertTrue(sess["ok"])
        priv = Ed25519PrivateKey.generate()
        attacker = Ed25519PrivateKey.generate()
        victim_pub_hex = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        victim_addr = WalletConnectionManager.derive_canonical_cide1_address(victim_pub_hex)
        alt_pub_hex = attacker.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        alt_addr = WalletConnectionManager.derive_canonical_cide1_address(alt_pub_hex)

        pub_hex, sig_hex = _sign_qr_challenge(
            priv,
            chain_id=mgr.chain_id,
            nonce=sess["nonce"],
            device_id=sess["device_id"],
            expires_at=sess["expires_at"],
            wallet_address=victim_addr,
        )

        # 1a. Missing proof rejected
        r_missing = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=victim_addr,
            chain_id=mgr.chain_id,
        )
        self.assertFalse(r_missing["ok"])
        self.assertIs(r_missing.get("ed25519_ownership_verified"), False)
        self.assertEqual(r_missing["error"], "MISSING_ED25519_OWNERSHIP_PROOF")

        # 1b. QR address substitution attack (valid sig for victim_addr submitted with alt_addr)
        r_subst = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=alt_addr,
            chain_id=mgr.chain_id,
            pub_hex=pub_hex,
            signature_hex=sig_hex,
        )
        self.assertFalse(r_subst["ok"])
        self.assertIs(r_subst.get("ed25519_ownership_verified"), False)
        self.assertEqual(r_subst["error"], "PUBKEY_ADDRESS_DERIVATION_MISMATCH")

        # 1c. OSS-HIGH-01: Attacker signs challenge with attacker's OWN valid Ed25519 key for victim's cide1 address!
        atk_pub, atk_sig_for_victim = _sign_qr_challenge(
            attacker,
            chain_id=mgr.chain_id,
            nonce=sess["nonce"],
            device_id=sess["device_id"],
            expires_at=sess["expires_at"],
            wallet_address=victim_addr,
        )
        r_spoof = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=victim_addr,
            chain_id=mgr.chain_id,
            pub_hex=atk_pub,
            signature_hex=atk_sig_for_victim,
        )
        self.assertFalse(r_spoof["ok"])
        self.assertIs(r_spoof.get("ed25519_ownership_verified"), False)
        self.assertEqual(r_spoof["error"], "PUBKEY_ADDRESS_DERIVATION_MISMATCH")

        # 1d. Chain ID mismatch rejected
        r_chain = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=victim_addr,
            chain_id="cide-mainnet-fake",
            pub_hex=pub_hex,
            signature_hex=sig_hex,
        )
        self.assertFalse(r_chain["ok"])
        self.assertEqual(r_chain["error"], "CHAIN_ID_MISMATCH")

        # 1e. Expired QR session rejected
        r_exp = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=victim_addr,
            chain_id=mgr.chain_id,
            pub_hex=pub_hex,
            signature_hex=sig_hex,
            now_unix=sess["expires_at"] + 5,
        )
        self.assertFalse(r_exp["ok"])
        self.assertEqual(r_exp["error"], "QR_SESSION_EXPIRED")

        # 1f. Valid one-time confirmation with matching canonical cide1 address succeeds, then replay is rejected
        r_ok = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=victim_addr,
            chain_id=mgr.chain_id,
            pub_hex=pub_hex,
            signature_hex=sig_hex,
            now_unix=sess["expires_at"] - 10,
        )
        self.assertTrue(r_ok["ok"])
        self.assertIs(r_ok["ed25519_ownership_verified"], True)
        r_replay = mgr.confirm_qr_pairing(
            nonce=sess["nonce"],
            wallet_address=victim_addr,
            chain_id=mgr.chain_id,
            pub_hex=pub_hex,
            signature_hex=sig_hex,
            now_unix=sess["expires_at"] - 5,
        )
        self.assertFalse(r_replay["ok"])
        self.assertEqual(r_replay["error"], "QR_SESSION_REPLAY_FORBIDDEN")

    def test_02_qr_pairing_allows_only_public_cide1_address(self) -> None:
        mgr = WalletConnectionManager()
        priv = Ed25519PrivateKey.generate()
        bad_inputs = [
            "0x742d35Cc6634C0532925a3b844Bc454e4438f44e",
            "a" * 64,
            "b" * 128,
            "cide1short",
            "CIDE1UPPERCASEADDRESS0000000000000001",
            "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu",
            "private_key=deadbeef",
        ]
        for bad_addr in bad_inputs:
            sess = mgr.create_qr_pairing_session(ttl_sec=120)
            pub_hex, sig_hex = _sign_qr_challenge(
                priv,
                chain_id=mgr.chain_id,
                nonce=sess["nonce"],
                device_id=sess["device_id"],
                expires_at=sess["expires_at"],
                wallet_address=bad_addr,
            )
            res = mgr.confirm_qr_pairing(
                nonce=sess["nonce"],
                wallet_address=bad_addr,
                chain_id=mgr.chain_id,
                pub_hex=pub_hex,
                signature_hex=sig_hex,
            )
            self.assertFalse(res["ok"], f"Bad address was unexpectedly accepted: {bad_addr}")

    def test_03_login_only_scope_strictly_enforced(self) -> None:
        mgr = WalletConnectionManager()
        priv = Ed25519PrivateKey.generate()
        pub_raw = priv.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw).hex()
        derived_addrs = WalletConnectionManager.derive_canonical_cide1_addresses(pub_raw, chain_id=mgr.chain_id)
        legit_addr = derived_addrs["ag1_canonical"]
        for forbidden_scope in ("TRANSFER", "VAULT", "ADMIN", "SIGN_TX", "WITHDRAW", ""):
            sess = mgr.create_qr_pairing_session(ttl_sec=120)
            self.assertIn("scope=LOGIN_ONLY", sess["qr_uri"])
            pub_hex, sig_hex = _sign_qr_challenge(
                priv,
                chain_id=mgr.chain_id,
                nonce=sess["nonce"],
                device_id=sess["device_id"],
                expires_at=sess["expires_at"],
                wallet_address=legit_addr,
                scope=forbidden_scope or "LOGIN_ONLY",
            )
            res = mgr.confirm_qr_pairing(
                nonce=sess["nonce"],
                wallet_address=legit_addr,
                chain_id=mgr.chain_id,
                scope=forbidden_scope,
                pub_hex=pub_hex,
                signature_hex=sig_hex,
            )
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], "QR_SCOPE_MUST_BE_LOGIN_ONLY")

        # Verify all canonical CIDE address derivations (AG1 canonical, AG2 CIDE409_V1, AG1 C54 testnet) pair cleanly
        for scheme_name in ("ag1_canonical", "ag2_cide409_v1", "ag1_c54_lab1"):
            cand_addr = derived_addrs[scheme_name]
            sess = mgr.create_qr_pairing_session(ttl_sec=120)
            pub_hex, sig_hex = _sign_qr_challenge(
                priv,
                chain_id=mgr.chain_id,
                nonce=sess["nonce"],
                device_id=sess["device_id"],
                expires_at=sess["expires_at"],
                wallet_address=cand_addr,
            )
            ok_res = mgr.confirm_qr_pairing(
                nonce=sess["nonce"],
                wallet_address=cand_addr,
                chain_id=mgr.chain_id,
                scope="LOGIN_ONLY",
                pub_hex=pub_hex,
                signature_hex=sig_hex,
            )
            self.assertTrue(ok_res["ok"], f"Canonical scheme {scheme_name} failed: {ok_res}")
            self.assertEqual(ok_res["scope"], "LOGIN_ONLY")
            self.assertIs(ok_res["transfer_authority"], False)
            self.assertIs(ok_res["vault_authority"], False)
            self.assertIs(ok_res["financial_signing_allowed"], False)
            self.assertIs(ok_res["vault_unlock_allowed"], False)

    def test_04_private_key_seed_and_financial_signing_impossible(self) -> None:
        self.assertFalse(assert_zero_secret_material({"private_key": "deadbeef"})["ok"])
        self.assertFalse(assert_zero_secret_material({"seed_phrase": "test"})["ok"])
        self.assertFalse(assert_zero_secret_material({"wallet_address": "a" * 64})["ok"])
        self.assertFalse(assert_zero_secret_material("f" * 128)["ok"])
        self.assertFalse(
            assert_zero_secret_material(
                {"note": "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu"}
            )["ok"]
        )
        self.assertFalse(
            assert_zero_secret_material(
                "abandon ability able about above absent absorb abstract absurd abuse access accident "
                "account accuse achieve acid acoustic acquire across act action actor actress actual"
            )["ok"]
        )

        for forbidden_path in (
            "/v1/rpc/tx/submit",
            "/v1/rpc/tx/prepare",
            "/v1/rpc/transfer",
            "/v1/rpc/vault/unlock",
            "/v1/rpc/dex/swap",
            "/v1/rpc/nft/mint",
            "/v1/rpc/tokens/create",
            "/v1/rpc/admin/rotate",
            "/api/v51/exchange/order",
            "/api/v51/ai/chat",
        ):
            self.assertFalse(
                validate_public_miner_rpc_path(forbidden_path)["ok"],
                f"Financial/private RPC path should be blocked: {forbidden_path}",
            )

        # Static verification: zero private key signing APIs inside cide_miner package
        for py_file in sorted(PKG_DIR.glob("*.py")):
            src = py_file.read_text(encoding="utf-8")
            self.assertNotIn("Ed25519PrivateKey", src, f"Private key API found in {py_file.name}")
            self.assertNotIn("BEGIN PRIVATE KEY", src, f"PEM private key found in {py_file.name}")

    def test_05_rpc_hijacking_and_rogue_server_rejected(self) -> None:
        self.assertTrue(validate_public_rpc_url("https://rpc.cidenetwork.com")["ok"])
        self.assertTrue(validate_public_rpc_url("https://cidenetwork.com:8443/rpc")["ok"])

        rogue_urls = [
            "",
            "https://evil.example.com",
            "https://rpc.cidenetwork.com.evil.com",
            "https://rpc.cidenetwork.com@evil.com",
            "https://user:pass@rpc.cidenetwork.com",
            "http://rpc.cidenetwork.com",
            "https://rpc.cidenetwork.com:9999",
            "https://mainnet.cidenetwork.com",
            "https://rpc.cidenetwork.com/mainnet",
            "http://100.64.60.11:29981",
            "http://169.254.169.254/latest/meta-data",
        ]
        for bad_url in rogue_urls:
            res = validate_public_rpc_url(bad_url)
            self.assertFalse(res["ok"], f"Rogue RPC URL was unexpectedly allowed: {bad_url}")

        # Loopback can also be strictly disabled for production mode
        self.assertFalse(validate_public_rpc_url("http://127.0.0.1:8120", allow_loopback=False)["ok"])

    def test_06_tls_and_server_authentication_strict(self) -> None:
        ctx = build_strict_tls_context()
        self.assertGreaterEqual(ctx.minimum_version, ssl.TLSVersion.TLSv1_2)
        self.assertTrue(ctx.check_hostname)
        self.assertEqual(ctx.verify_mode, ssl.CERT_REQUIRED)

    def test_07_fake_pow_fake_reward_and_duplicate_share_rejected(self) -> None:
        # 7a. Real double-SHA256 PoW proof check
        miner = BoundedRealPoWMiner(miner_id=VALID_CIDE_ADDR, max_hashes_per_call=25_000)
        work = miner.mine_slice(header_prefix="cide-sec-gate|1", difficulty_prefix="00", start_nonce=1)
        self.assertTrue(work["ok"] and work["found"])
        self.assertTrue(work["hash"].startswith("00"))

        # 7b. Reward ledger rejects unfinalized / insufficient quorum / wrong chain / duplicate (height, block_hash)
        ledger = AG6CanonicalRewardLedger(chain_id="cide-testnet-v5-private-4host")
        bhash = "00" + "1" * 62

        # Fake reward on wrong chain rejected
        r_wrong_pending = ledger.record_pending_proof_reward(
            height=100,
            block_hash=bhash,
            wallet_address=VALID_CIDE_ADDR,
            reward_cide=1,
            mode="POW",
            chain_id="cide-fake-chain",
        )
        self.assertFalse(r_wrong_pending["ok"])
        self.assertEqual(r_wrong_pending["error"], "C131_CHAIN_ID_MISMATCH")

        # Valid pending record succeeds once; duplicate share for same (height, block_hash, channel) rejected
        r_pend = ledger.record_pending_proof_reward(
            height=100,
            block_hash=bhash,
            wallet_address=VALID_CIDE_ADDR,
            reward_cide=1,
            mode="POW",
            chain_id="cide-testnet-v5-private-4host",
        )
        self.assertTrue(r_pend["ok"])
        r_dup_pend = ledger.record_pending_proof_reward(
            height=100,
            block_hash=bhash,
            wallet_address=VALID_CIDE_ADDR,
            reward_cide=1,
            mode="POW",
            chain_id="cide-testnet-v5-private-4host",
        )
        self.assertFalse(r_dup_pend["ok"])
        self.assertEqual(r_dup_pend["error"], "C131_DUPLICATE_BLOCK_REWARD_CLAIM")

        # Unfinalized block or insufficient quorum (< 3/4) rejected
        r_unfin = ledger.finalize_block_reward(
            height=100,
            block_hash=bhash,
            chain_id="cide-testnet-v5-private-4host",
            block_finalized=False,
            quorum_signatures=3,
            mode="POW",
        )
        self.assertFalse(r_unfin["ok"])
        self.assertEqual(r_unfin["error"], "C131_BLOCK_NOT_FINALIZED")

        r_low_q = ledger.finalize_block_reward(
            height=100,
            block_hash=bhash,
            chain_id="cide-testnet-v5-private-4host",
            block_finalized=True,
            quorum_signatures=2,
            mode="POW",
        )
        self.assertFalse(r_low_q["ok"])
        self.assertEqual(r_low_q["error"], "C131_INSUFFICIENT_QUORUM_3_OF_4_REQUIRED")

        # Valid 3/4 finalized quorum succeeds ONCE, then replay is rejected
        r_valid = ledger.finalize_block_reward(
            height=100,
            block_hash=bhash,
            chain_id="cide-testnet-v5-private-4host",
            block_finalized=True,
            quorum_signatures=3,
            mode="POW",
        )
        self.assertTrue(r_valid["ok"])

        r_dup_fin = ledger.finalize_block_reward(
            height=100,
            block_hash=bhash,
            chain_id="cide-testnet-v5-private-4host",
            block_finalized=True,
            quorum_signatures=3,
            mode="POW",
        )
        self.assertFalse(r_dup_fin["ok"])
        self.assertEqual(r_dup_fin["error"], "C131_REWARD_ALREADY_FINALIZED")

    def test_08_malicious_update_and_tampered_binary_defenses(self) -> None:
        # 8a. Zero auto-updater or dynamic code execution in package
        dangerous_patterns = (
            r"(?<!\.)\beval\s*\(",
            r"(?<!\.)\bexec\s*\(",
            r"\b__import__\s*\(",
            r"auto_update",
            r"self_update",
        )
        for py_file in sorted(PKG_DIR.glob("*.py")):
            src = py_file.read_text(encoding="utf-8")
            for pat in dangerous_patterns:
                self.assertIsNone(re.search(pat, src), f"Dangerous pattern {pat} in {py_file.name}")

        # 8b. Fail-closed SHA-256 tamper verification
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "CIDE_Miner.exe"
            p.write_bytes(b"LEGIT_MINER_BINARY_PAYLOAD")
            import hashlib

            good_sha = hashlib.sha256(b"LEGIT_MINER_BINARY_PAYLOAD").hexdigest()
            self.assertTrue(verify_artifact_sha256(str(p), good_sha)["ok"])

            # Tamper 1 byte -> fail-closed rejection
            p.write_bytes(b"TAMPERED_MINER_BINARY_PAYLOAD")
            tampered = verify_artifact_sha256(str(p), good_sha)
            self.assertFalse(tampered["ok"])
            self.assertEqual(tampered["error"], "ARTIFACT_SHA256_MISMATCH_TAMPER_DETECTED")

    def test_09_github_cicd_and_signpath_authorization_boundaries(self) -> None:
        wf = WORKFLOW_PATH.read_text(encoding="utf-8")
        # Default permissions must be strictly read-only
        self.assertIn("permissions:\n  contents: read", wf.replace("\r\n", "\n"))
        # SignPath job must be gated on release tags + explicit approval variable + protected environment
        self.assertIn("startsWith(github.ref, 'refs/tags/v')", wf)
        self.assertIn("vars.SIGNPATH_FOUNDATION_APPROVED == 'true'", wf)
        self.assertIn("environment: signpath-release", wf)
        # Unsigned build must not receive SignPath API token
        build_section, sign_section = wf.split("signpath-sign:", 1)
        self.assertNotIn("${{ secrets.SIGNPATH_API_TOKEN }}", build_section)
        self.assertIn("${{ secrets.SIGNPATH_API_TOKEN }}", sign_section)

        # OSS-MED-01: Every GitHub Action must be pinned to a full 40-char commit SHA
        uses_refs = re.findall(r"uses:\s*([^\s#]+)", wf)
        self.assertGreaterEqual(len(uses_refs), 5)
        for ref in uses_refs:
            self.assertRegex(
                ref,
                r"^[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+@[0-9a-f]{40}$",
                f"GitHub Action not pinned to 40-char commit SHA: {ref}",
            )
        # OSS-MED-01: Reproducible build env & --require-hashes enforcement
        self.assertIn("SOURCE_DATE_EPOCH:", wf)
        self.assertIn("PYTHONHASHSEED:", wf)
        self.assertIn("--require-hashes", wf)
        for req_name in ("requirements.txt", "requirements-build.txt"):
            req_text = (REPO_ROOT / req_name).read_text(encoding="utf-8")
            self.assertIn("==", req_text, f"{req_name} missing exact version pins")
            self.assertIn("--hash=sha256:", req_text, f"{req_name} missing SHA-256 hashes")
        self.assertIn("pyinstaller==", (REPO_ROOT / "requirements-build.txt").read_text(encoding="utf-8"))

    def test_11_oss_high_02_exact_rpc_method_and_path_parity(self) -> None:
        # Exact (method, path) matches for AG6LiveRPCClient + AG1 mining RPC
        self.assertTrue(validate_public_miner_rpc_path("/v1/rpc/chain/status", method="GET")["ok"])
        self.assertTrue(validate_public_miner_rpc_path("/v1/rpc/mining/template", method="GET")["ok"])
        self.assertTrue(validate_public_miner_rpc_path("/v1/rpc/mining/submit-contribution", method="POST")["ok"])
        self.assertTrue(validate_public_miner_rpc_path("/v1/rpc/wallet/balance?account=cide1test", method="GET")["ok"])
        self.assertTrue(validate_public_miner_rpc_path("/v1/rpc/explorer/rewards?account=cide1test", method="GET")["ok"])

        # Wrong HTTP methods must fail closed
        self.assertFalse(validate_public_miner_rpc_path("/v1/rpc/wallet/balance", method="POST")["ok"])
        self.assertFalse(validate_public_miner_rpc_path("/v1/rpc/mining/template", method="POST")["ok"])
        self.assertFalse(validate_public_miner_rpc_path("/v1/rpc/mining/submit-contribution", method="GET")["ok"])

        # Legitimate PoW share payload with public block hashes must pass zero-secret check
        self.assertTrue(
            assert_zero_secret_material(
                {
                    "chain_id": "cide-testnet-v5-private-4host",
                    "genesis_hash": "0" * 64,
                    "prev_hash": "1" * 64,
                    "pow_hash": "00" + "2" * 62,
                    "wallet_address": VALID_CIDE_ADDR,
                }
            )["ok"]
        )

    def test_10_wallet_and_blockchain_core_strictly_isolated(self) -> None:
        forbidden_private_refs = (
            "ag1_testnet_node_product",
            "cide_unified_integration",
            "WORKTREE_DEX_SETTLEMENT",
            "canonical_web_server",
            "100.64.60.",
            "CIDE_WALLET_VAULT_SECRET",
            "ag2_account_relay",
        )
        for py_file in sorted(PKG_DIR.glob("*.py")):
            src = py_file.read_text(encoding="utf-8")
            for ref in forbidden_private_refs:
                self.assertNotIn(ref, src, f"Private core reference '{ref}' leaked in {py_file.name}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
