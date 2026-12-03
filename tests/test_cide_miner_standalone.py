"""Standalone verification suite for CIDE Miner OSS (Apache-2.0)."""
from __future__ import annotations

import pathlib
import re
import tempfile

from cide_miner.cide_branding import generate_cide_logo_png_bytes
from cide_miner.i18n_60_languages import SUPPORTED_60_LOCALES
from cide_miner.manager_core import CIDEPoWPoSManagerController
from cide_miner.pow_host_guard import BoundedRealPoWMiner, check_pow_host_authorization
from cide_miner.public_rpc_guard import (
    assert_zero_secret_material,
    validate_public_miner_rpc_path,
    validate_public_rpc_url,
)
from cide_miner.qr_iso18004 import generate_iso18004_qr


PKG_DIR = pathlib.Path(__file__).resolve().parent.parent / "cide_miner"


def test_zero_private_ag1_or_private_key_references() -> None:
    forbidden_patterns = [
        r"ag1_testnet_node_product",
        r"Ed25519PrivateKey",
        r"BEGIN\s+PRIVATE\s+KEY",
        r"100\.64\.60\.",
    ]
    for py_file in sorted(PKG_DIR.glob("*.py")):
        src = py_file.read_text(encoding="utf-8")
        for pat in forbidden_patterns:
            assert not re.search(pat, src), f"Forbidden pattern {pat} found in {py_file.name}"


def test_restricted_public_rpc_allowlist_and_secret_rejection() -> None:
    assert validate_public_rpc_url("https://rpc.cidenetwork.com")["ok"] is True
    assert validate_public_rpc_url("https://cidenetwork.com:8443/rpc")["ok"] is True
    assert validate_public_rpc_url("http://rpc.cidenetwork.com")["ok"] is False
    assert validate_public_rpc_url("http://100.64.60.11:29981")["ok"] is False

    assert validate_public_miner_rpc_path("/v1/rpc/mining/status", method="GET")["ok"] is True
    assert validate_public_miner_rpc_path("/v1/rpc/mining/submit-pow-pos-work", method="POST")["ok"] is True
    assert validate_public_miner_rpc_path("/v1/rpc/mining/submit-pow-pos-work", method="GET")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/tx/submit")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/vault/balance")["ok"] is False
    assert validate_public_miner_rpc_path("/v1/rpc/dex/swap/quote")["ok"] is False

    assert assert_zero_secret_material({"wallet_address": "cide1abc"})["ok"] is True
    assert assert_zero_secret_material({"private_key": "deadbeef"})["ok"] is False
    assert assert_zero_secret_material("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu")["ok"] is False


def test_wallet_qr_pairing_mining_and_60_languages_preserved() -> None:
    assert len(SUPPORTED_60_LOCALES) >= 60
    logo = generate_cide_logo_png_bytes(64)
    assert logo.startswith(b"\x89PNG")

    qr = generate_iso18004_qr("cide://miner-pair?addr=cide1test00000000000000000000000000000001")
    assert qr.get("ok") is True

    assert check_pow_host_authorization("LOCAL_DESKTOP")["ok"] is True
    assert check_pow_host_authorization("VPS_CLOUD", provider_tos_approved=False)["ok"] is False

    miner = BoundedRealPoWMiner(miner_id="cide1test", max_hashes_per_call=20_000)
    res = miner.mine_slice(header_prefix="cide-oss-test|1", difficulty_prefix="00", start_nonce=1)
    assert res["ok"] is True
    assert res["found"] is True
    assert res["hash"].startswith("00")

    with tempfile.TemporaryDirectory() as td:
        ctrl = CIDEPoWPoSManagerController(
            config_dir=pathlib.Path(td),
            rpc_url="https://rpc.cidenetwork.com",
        )
        snap = ctrl.snapshot_status()
        assert snap["ok"] is True
        assert snap["mainnet_status"] == "BLOCKED"
        assert snap["real_signing_enabled"] is False
