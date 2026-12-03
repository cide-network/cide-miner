"""C10000050: Real ISO/IEC 18004 QR Code Generator for CIDE Wallet Pairing.

Produces genuine scannable ISO-18004 QR codes (NEVER visual hash placeholders) using `qrcode` + `Pillow`.
"""
from __future__ import annotations

import io
from typing import Any


def generate_iso18004_qr(uri_text: str, *, box_size: int = 8, border: int = 3) -> dict[str, Any]:
    """Generates a real ISO/IEC 18004 QR code PNG byte payload and boolean matrix."""
    import qrcode
    from qrcode.constants import ERROR_CORRECT_M

    if not uri_text or not uri_text.strip():
        raise ValueError("QR_PAYLOAD_EMPTY")

    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=max(2, int(box_size)),
        border=max(2, int(border)),
    )
    qr.add_data(uri_text.strip())
    qr.make(fit=True)

    matrix = qr.get_matrix()
    img = qr.make_image(fill_color="#0B1020", back_color="#FFFFFF").convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    return {
        "ok": True,
        "standard": "ISO/IEC 18004",
        "qr_version": int(qr.version),
        "error_correction": "M",
        "module_count": len(matrix),
        "png_bytes": png_bytes,
        "png_size_bytes": len(png_bytes),
        "matrix": matrix,
    }

