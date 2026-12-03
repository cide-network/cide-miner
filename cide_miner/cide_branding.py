"""C10000050: CIDE Network Official Emblem & Application Icon Generator (Gold · Royal Blue · Obsidian)."""
from __future__ import annotations

import io
from pathlib import Path


def generate_cide_logo_png_bytes(size: int = 256) -> bytes:
    """Renders a crisp CIDE Network gold & royal-blue obsidian emblem PNG."""
    from PIL import Image, ImageDraw

    s = max(64, int(size))
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Outer obsidian rounded badge
    pad = int(s * 0.05)
    draw.rounded_rectangle(
        [pad, pad, s - pad, s - pad],
        radius=int(s * 0.22),
        fill=(11, 16, 32, 255),
        outline=(212, 175, 55, 255),
        width=max(2, int(s * 0.03)),
    )

    # Inner royal blue energy ring
    r1 = int(s * 0.16)
    draw.ellipse(
        [r1, r1, s - r1, s - r1],
        outline=(56, 189, 248, 255),
        width=max(2, int(s * 0.045)),
    )

    # CIDE Gold geometric C-arc
    r2 = int(s * 0.27)
    draw.arc(
        [r2, r2, s - r2, s - r2],
        start=42,
        end=318,
        fill=(245, 196, 81, 255),
        width=max(4, int(s * 0.11)),
    )

    # Center blue-gold node diamond
    cx, cy = s // 2, s // 2
    d = int(s * 0.09)
    draw.polygon(
        [(cx, cy - d), (cx + d, cy), (cx, cy + d), (cx - d, cy)],
        fill=(245, 196, 81, 255),
        outline=(56, 189, 248, 255),
    )

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def ensure_cide_icon_files(out_dir: Path) -> tuple[Path, Path]:
    """Writes cide_logo.png and multi-resolution cide_logo.ico for PyInstaller & Qt window icon."""
    from PIL import Image

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    png_path = out_dir / "cide_logo.png"
    ico_path = out_dir / "cide_logo.ico"

    png_bytes = generate_cide_logo_png_bytes(256)
    png_path.write_bytes(png_bytes)

    img = Image.open(io.BytesIO(png_bytes))
    img.save(ico_path, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    return png_path, ico_path

