"""C10000052: CIDE MINING — Compact Premium Zero-Scroll PySide6/Qt6 Desktop Application.

Fits completely inside 1366x768 standard screens (620x680 default) with ZERO scrolling:
- Crisp anti-aliased vector icons (QPainter HiDPI — zero broken Unicode symbols).
- ~30% more compact cards & spacing while preserving readability and approved colors.
- Wallet section: 2 clean options only (QR ile bağlan [real QR icon] · Manuel adres [modern keyboard icon]); wallet.txt removed.
- Compact live chart + Kesinleşen kazanç & Bekleyen kazanç side-by-side.
- Always-visible full-width emerald MADENCİLİĞİ BAŞLAT / crimson MADENCİLİĞİ DURDUR button.
- Settings dialog (60 languages, 3 themes, PoS Stake, profiles, AG6 C142 logs) preserved intact.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

from cide_miner.cide_branding import generate_cide_logo_png_bytes
from cide_miner.manager_core import (
    CIDEPoWPoSManagerController,
    SUPPORTED_60_LOCALES,
    UI_STRINGS,
    build_power_profile,
)
from cide_miner.qr_iso18004 import generate_iso18004_qr

APP_VERSION = "2.6.0-testnet-rc1"


def _build_qss(theme: str) -> str:
    t = theme.upper()
    if t == "LIGHT":
        outer, shell, card, subcard, border, fg, muted, gold, blue = (
            "#E2E8F0", "#F8FAFC", "#FFFFFF", "#F1F5F9", "#CBD5E1", "#0F172A", "#64748B", "#B45309", "#0284C7"
        )
        pill_active_bg, pill_active_fg = "#0F172A", "#FFFFFF"
        badge_bg, badge_fg = "#E2E8F0", "#0F172A"
        groove_bg, handle_bg = "#CBD5E1", "#0F172A"
    elif t == "SYSTEM":
        outer, shell, card, subcard, border, fg, muted, gold, blue = (
            "#0E1015", "#161920", "#132038", "#172540", "#26334D", "#F3F4F6", "#9CA3AF", "#F2C94C", "#60A5FA"
        )
        pill_active_bg, pill_active_fg = "#2A3548", "#FFFFFF"
        badge_bg, badge_fg = "#252932", "#E5E7EB"
        groove_bg, handle_bg = "#232B3A", "#FFFFFF"
    else:  # DARK — Approved CIDE MINING Palette
        outer, shell, card, subcard, border, fg, muted, gold, blue = (
            "#0B0C0F", "#131519", "#0E1B30", "#111F36", "#1D2C46", "#F3F4F6", "#94A3B8", "#F2C94C", "#60A5FA"
        )
        pill_active_bg, pill_active_fg = "#252F40", "#FFFFFF"
        badge_bg, badge_fg = "#252932", "#E5E7EB"
        groove_bg, handle_bg = "#252D3D", "#FFFFFF"

    return f"""
    QMainWindow, QDialog {{ background-color: {outer}; color: {fg}; font-family: 'Segoe UI', 'Inter', sans-serif; font-size: 13px; }}
    QWidget {{ color: {fg}; font-family: 'Segoe UI', 'Inter', sans-serif; }}
    QFrame#Shell {{ background-color: {shell}; border: 1px solid #252830; border-radius: 14px; }}
    QFrame#Divider {{ background-color: #252830; max-height: 1px; min-height: 1px; }}
    QFrame#Card {{ background-color: {card}; border: 1px solid {border}; border-radius: 11px; }}
    QLabel#BrandTitle {{ font-size: 16px; font-weight: 800; color: {gold}; letter-spacing: 0.4px; background: transparent; }}
    QLabel#BrandSub {{ font-size: 11px; color: {muted}; background: transparent; }}
    QLabel#CardTitle {{ font-size: 13px; font-weight: 700; color: {fg}; background: transparent; }}
    QLabel#Muted {{ font-size: 11.5px; color: {muted}; background: transparent; }}
    QLabel#SmallMuted {{ font-size: 10.5px; color: {muted}; background: transparent; }}
    QLabel#KpiValue {{ font-size: 16px; font-weight: 700; color: {fg}; background: transparent; }}
    QLabel#GoldPct {{ font-size: 13px; font-weight: 700; color: {gold}; background: transparent; }}
    QLabel#EmeraldVal {{ font-size: 14px; font-weight: 700; color: #22C55E; background: transparent; }}
    QLabel#WhiteVal {{ font-size: 14px; font-weight: 700; color: {fg}; background: transparent; }}
    QLabel#TestnetBadge {{ background-color: {badge_bg}; color: {badge_fg}; border: 1px solid #353A45; border-radius: 7px; padding: 3px 10px; font-weight: 700; font-size: 11.5px; }}
    QPushButton#GearBtn {{ background-color: transparent; border: 1px solid transparent; border-radius: 7px; padding: 4px; }}
    QPushButton#GearBtn:hover {{ border-color: #353A45; background-color: {badge_bg}; }}
    QPushButton#ModePill {{ background-color: transparent; color: {muted}; border: none; border-radius: 7px; padding: 4px 12px; font-weight: 600; font-size: 12.5px; }}
    QPushButton#ModePill:hover {{ color: {fg}; }}
    QPushButton#ModePill[active="true"] {{ background-color: {pill_active_bg}; color: {pill_active_fg}; font-weight: 700; }}
    QPushButton#WalletTile {{ background-color: {subcard}; color: {fg}; border: 1px solid {border}; border-radius: 9px; padding: 9px 12px; font-weight: 600; font-size: 12.5px; text-align: center; }}
    QPushButton#WalletTile:hover {{ border-color: {blue}; background-color: #152745; }}
    QPushButton#MiniStep {{ background-color: {subcard}; color: {fg}; border: 1px solid {border}; border-radius: 5px; padding: 1px 7px; font-weight: 700; font-size: 12px; }}
    QPushButton#MiniStep:hover {{ border-color: {blue}; }}
    QPushButton#StartBig {{ background-color: #165B3F; color: #ECFDF5; border: 1px solid #1E7A54; border-radius: 9px; padding: 10px 18px; font-size: 13.5px; font-weight: 800; letter-spacing: 0.4px; }}
    QPushButton#StartBig:hover {{ background-color: #1B724E; }}
    QPushButton#StopBig {{ background-color: #991B1B; color: #FEF2F2; border: 1px solid #DC2626; border-radius: 9px; padding: 10px 18px; font-size: 13.5px; font-weight: 800; letter-spacing: 0.4px; }}
    QPushButton#StopBig:hover {{ background-color: #B91C1C; }}
    QSlider::groove:horizontal {{ height: 7px; background: {groove_bg}; border-radius: 3.5px; }}
    QSlider::sub-page:horizontal {{ background: #2D3B55; border-radius: 3.5px; }}
    QSlider::handle:horizontal {{ background: {handle_bg}; border: 2px solid #0E1B30; width: 16px; height: 16px; margin: -5px 0; border-radius: 8px; }}
    QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {{ background-color: {subcard}; color: {fg}; border: 1px solid {border}; border-radius: 8px; padding: 6px 9px; }}
    QPushButton#DialogPrimary {{ background-color: #1D4ED8; color: #FFFFFF; border: none; border-radius: 8px; padding: 8px 14px; font-weight: 700; }}
    QPushButton#DialogPrimary:hover {{ background-color: #2563EB; }}
    """


def run_gui(config_dir: Path, screenshots_dir: Path | None = None, force_theme: str | None = None) -> None:
    from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
    from PySide6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF
    from PySide6.QtWidgets import (
        QApplication,
        QComboBox,
        QDialog,
        QFrame,
        QGridLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QPlainTextEdit,
        QPushButton,
        QSlider,
        QSpinBox,
        QTabWidget,
        QVBoxLayout,
        QWidget,
    )

    def _make_vector_icon(kind: str, color_hex: str, size: int = 20) -> QIcon:
        """Draws crisp anti-aliased HiDPI vector icons natively via QPainter (zero broken Unicode glyphs)."""
        scale = 2
        px = QPixmap(size * scale, size * scale)
        px.setDevicePixelRatio(scale)
        px.fill(Qt.GlobalColor.transparent)
        p = QPainter(px)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(color_hex), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        s = float(size)

        if kind == "hex":
            cx, cy, r = s / 2, s / 2, s * 0.40
            pts = [QPointF(cx + r * math.cos(math.radians(60 * i - 30)), cy + r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
            p.drawPolygon(QPolygonF(pts))
        elif kind == "gear":
            cx, cy = s / 2, s / 2
            p.drawEllipse(QPointF(cx, cy), s * 0.16, s * 0.16)
            p.drawEllipse(QPointF(cx, cy), s * 0.30, s * 0.30)
            for i in range(8):
                ang = math.radians(i * 45)
                p.drawLine(
                    QPointF(cx + math.cos(ang) * s * 0.30, cy + math.sin(ang) * s * 0.30),
                    QPointF(cx + math.cos(ang) * s * 0.42, cy + math.sin(ang) * s * 0.42),
                )
        elif kind == "hashrate":
            p.drawRoundedRect(QRectF(s * 0.14, s * 0.16, s * 0.72, s * 0.68), 3, 3)
            path = QPainterPath()
            path.moveTo(s * 0.24, s * 0.54)
            path.lineTo(s * 0.38, s * 0.54)
            path.lineTo(s * 0.48, s * 0.34)
            path.lineTo(s * 0.58, s * 0.66)
            path.lineTo(s * 0.66, s * 0.50)
            path.lineTo(s * 0.76, s * 0.50)
            p.drawPath(path)
        elif kind == "earnings":
            p.drawRoundedRect(QRectF(s * 0.15, s * 0.24, s * 0.70, s * 0.54), 3, 3)
            p.drawLine(QPointF(s * 0.15, s * 0.42), QPointF(s * 0.85, s * 0.42))
            p.drawEllipse(QPointF(s * 0.68, s * 0.58), s * 0.05, s * 0.05)
        elif kind == "network":
            top = QPointF(s * 0.50, s * 0.22)
            bl = QPointF(s * 0.24, s * 0.74)
            br = QPointF(s * 0.76, s * 0.74)
            p.drawLine(top, bl)
            p.drawLine(top, br)
            p.drawLine(bl, br)
            p.setBrush(QColor(color_hex))
            for pt in (top, bl, br):
                p.drawEllipse(pt, s * 0.09, s * 0.09)
        elif kind == "qr":
            # Crisp 3-finder-square QR vector icon
            p.drawRect(QRectF(s * 0.14, s * 0.14, s * 0.26, s * 0.26))
            p.drawRect(QRectF(s * 0.60, s * 0.14, s * 0.26, s * 0.26))
            p.drawRect(QRectF(s * 0.14, s * 0.60, s * 0.26, s * 0.26))
            p.setBrush(QColor(color_hex))
            p.drawRect(QRectF(s * 0.22, s * 0.22, s * 0.10, s * 0.10))
            p.drawRect(QRectF(s * 0.68, s * 0.22, s * 0.10, s * 0.10))
            p.drawRect(QRectF(s * 0.22, s * 0.68, s * 0.10, s * 0.10))
            p.drawRect(QRectF(s * 0.58, s * 0.58, s * 0.10, s * 0.10))
            p.drawRect(QRectF(s * 0.74, s * 0.74, s * 0.10, s * 0.10))
            p.drawRect(QRectF(s * 0.74, s * 0.58, s * 0.08, s * 0.08))
            p.drawRect(QRectF(s * 0.58, s * 0.74, s * 0.08, s * 0.08))
        elif kind == "keyboard":
            # Modern sleek keyboard icon
            p.drawRoundedRect(QRectF(s * 0.10, s * 0.24, s * 0.80, s * 0.52), 3, 3)
            for rx in (0.22, 0.36, 0.50, 0.64, 0.76):
                p.drawPoint(QPointF(s * rx, s * 0.40))
                p.drawPoint(QPointF(s * rx, s * 0.52))
            p.drawLine(QPointF(s * 0.30, s * 0.64), QPointF(s * 0.70, s * 0.64))
        elif kind == "power":
            p.drawArc(QRectF(s * 0.20, s * 0.22, s * 0.60, s * 0.60), 130 * 16, 280 * 16)
            p.drawLine(QPointF(s * 0.50, s * 0.14), QPointF(s * 0.50, s * 0.48))

        p.end()
        return QIcon(px)

    def _icon_label(kind: str, color_hex: str, size: int = 18) -> QLabel:
        lb = QLabel()
        lb.setPixmap(_make_vector_icon(kind, color_hex, size).pixmap(size, size))
        lb.setFixedSize(size, size)
        lb.setStyleSheet("background: transparent;")
        return lb

    class CompactPerformanceChart(QWidget):
        """Compact dashed-grid live QPainter chart (~30% shorter for 1366x768 zero-scroll fit)."""

        def __init__(self) -> None:
            super().__init__()
            self.setFixedHeight(64)
            self._pts: list[float] = []

        def set_points(self, pts: list[float]) -> None:
            self._pts = list(pts[-60:])
            self.update()

        def paintEvent(self, _e) -> None:
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            w, h = self.width(), self.height()
            pad_x, top_y, bot_y = 4, 8, h - 8

            dash_pen = QPen(QColor("#233452"), 1.0, Qt.PenStyle.DashLine)
            dash_pen.setDashPattern([5, 6])
            p.setPen(dash_pen)
            for frac in (0.18, 0.50, 0.80):
                y = int(top_y + (bot_y - top_y) * frac)
                p.drawLine(pad_x, y, w - pad_x, y)

            line_pen = QPen(QColor("#3B82F6"), 2.2)
            p.setPen(line_pen)
            if len(self._pts) < 2 or max(self._pts) <= 0.0:
                p.drawLine(pad_x, bot_y, w - pad_x, bot_y)
                return

            vmax = max(max(self._pts), 1.0)
            usable_w = max(1, w - 2 * pad_x)
            usable_h = max(1, bot_y - top_y)
            step = usable_w / max(1, len(self._pts) - 1)
            path = QPainterPath()
            fill = QPainterPath()
            for i, val in enumerate(self._pts):
                x = pad_x + i * step
                y = bot_y - usable_h * (val / vmax)
                if i == 0:
                    path.moveTo(x, y)
                    fill.moveTo(x, bot_y)
                    fill.lineTo(x, y)
                else:
                    path.lineTo(x, y)
                    fill.lineTo(x, y)
            fill.lineTo(pad_x + (len(self._pts) - 1) * step, bot_y)
            fill.closeSubpath()
            grad = QLinearGradient(0, top_y, 0, bot_y)
            grad.setColorAt(0.0, QColor(59, 130, 246, 75))
            grad.setColorAt(1.0, QColor(59, 130, 246, 5))
            p.fillPath(fill, grad)
            p.drawPath(path)

    app = QApplication.instance() or QApplication(sys.argv)
    ctrl = CIDEPoWPoSManagerController(config_dir=config_dir)
    if force_theme:
        ctrl.settings["theme"] = force_theme.upper()
    ctrl.refresh_live_rpc_status()

    logo_pix = QPixmap()
    logo_pix.loadFromData(generate_cide_logo_png_bytes(128))
    win = QMainWindow()
    win.setWindowTitle("CIDE MINING — PoW & PoS Manager")
    win.setWindowIcon(QIcon(logo_pix))
    # Fits 100% inside 1366x768 with ZERO scrolling!
    win.resize(620, 680)
    win.setMinimumSize(540, 630)

    outer = QWidget()
    win.setCentralWidget(outer)
    outer_lay = QVBoxLayout(outer)
    outer_lay.setContentsMargins(10, 8, 10, 8)

    shell = QFrame()
    shell.setObjectName("Shell")
    shell_lay = QVBoxLayout(shell)
    shell_lay.setContentsMargins(14, 12, 14, 10)
    shell_lay.setSpacing(9)
    outer_lay.addWidget(shell, 1)

    def _s(key: str) -> str:
        loc = str(ctrl.settings.get("locale", "tr"))
        return UI_STRINGS.get(loc, UI_STRINGS["en"]).get(key, UI_STRINGS["en"][key])

    # === 1. COMPACT TOP HEADER ===
    hdr = QHBoxLayout()
    hdr.setSpacing(8)
    hdr.addWidget(_icon_label("hex", "#E6B84C", 24), alignment=Qt.AlignmentFlag.AlignVCenter)

    brand_col = QVBoxLayout()
    brand_col.setSpacing(0)
    lbl_brand = QLabel("CIDE MINING")
    lbl_brand.setObjectName("BrandTitle")
    lbl_sub = QLabel("PoW & PoS Manager")
    lbl_sub.setObjectName("BrandSub")
    brand_col.addWidget(lbl_brand)
    brand_col.addWidget(lbl_sub)
    hdr.addLayout(brand_col)
    hdr.addStretch(1)

    testnet_badge = QLabel("Testnet")
    testnet_badge.setObjectName("TestnetBadge")
    hdr.addWidget(testnet_badge)

    btn_gear = QPushButton()
    btn_gear.setObjectName("GearBtn")
    btn_gear.setIcon(_make_vector_icon("gear", "#94A3B8", 18))
    btn_gear.setIconSize(QSize(18, 18))
    btn_gear.setFixedSize(30, 30)
    btn_gear.setToolTip("Ayarlar · 60 Dil · Tema · PoS Stake · Gelişmiş Loglar")
    hdr.addWidget(btn_gear)
    shell_lay.addLayout(hdr)

    div = QFrame()
    div.setObjectName("Divider")
    shell_lay.addWidget(div)

    # === 2. COMPACT 3 KPI CARDS ===
    kpi_row = QHBoxLayout()
    kpi_row.setSpacing(9)

    def _kpi_card(icon_kind: str, label: str, val_txt: str) -> tuple[QFrame, QLabel]:
        c = QFrame()
        c.setObjectName("Card")
        cl = QVBoxLayout(c)
        cl.setContentsMargins(11, 8, 11, 9)
        cl.setSpacing(3)
        top_r = QHBoxLayout()
        top_r.setSpacing(6)
        top_r.addWidget(_icon_label(icon_kind, "#60A5FA", 16))
        lb = QLabel(label)
        lb.setObjectName("Muted")
        top_r.addWidget(lb)
        top_r.addStretch(1)
        vl = QLabel(val_txt)
        vl.setObjectName("KpiValue")
        cl.addLayout(top_r)
        cl.addWidget(vl)
        return c, vl

    c_hr, val_hr = _kpi_card("hashrate", "Hashrate", "0 H/s")
    c_tot, val_tot = _kpi_card("earnings", "Toplam kazanç", "0 CIDE")
    c_net, val_net = _kpi_card("network", "Ağ bağlantısı", "Bağlı değil")
    kpi_row.addWidget(c_hr, 1)
    kpi_row.addWidget(c_tot, 1)
    kpi_row.addWidget(c_net, 1)
    shell_lay.addLayout(kpi_row)

    # === 3. COMPACT MADENCİLİK MODU & CPU / CORES / RAM CARD ===
    mode_card = QFrame()
    mode_card.setObjectName("Card")
    ml = QVBoxLayout(mode_card)
    ml.setContentsMargins(13, 10, 13, 10)
    ml.setSpacing(6)

    top_mode_row = QHBoxLayout()
    lbl_mode_title = QLabel("Madencilik modu")
    lbl_mode_title.setObjectName("CardTitle")
    top_mode_row.addWidget(lbl_mode_title)
    top_mode_row.addStretch(1)

    pill_buttons: dict[str, QPushButton] = {}
    for code, text in (("POW", "PoW"), ("POS", "PoS"), ("HYBRID", "Hibrit")):
        b = QPushButton(text)
        b.setObjectName("ModePill")
        b.setFixedHeight(28)
        b.setProperty("active", str(ctrl.settings["mode"]) == code)
        top_mode_row.addWidget(b)
        pill_buttons[code] = b
    ml.addLayout(top_mode_row)

    def _select_mode(m_code: str) -> None:
        ctrl.update_settings(mode=m_code)
        for c_key, btn in pill_buttons.items():
            btn.setProperty("active", c_key == m_code)
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    for code, btn in pill_buttons.items():
        btn.clicked.connect(lambda _chk=False, mc=code: _select_mode(mc))

    cpu_hdr = QHBoxLayout()
    lbl_cpu_t = QLabel("İşlemci gücü")
    lbl_cpu_t.setObjectName("Muted")
    lbl_cpu_pct = QLabel(f"%{ctrl.settings['cpu_percent']}")
    lbl_cpu_pct.setObjectName("GoldPct")
    cpu_hdr.addWidget(lbl_cpu_t)
    cpu_hdr.addStretch(1)
    cpu_hdr.addWidget(lbl_cpu_pct)
    ml.addLayout(cpu_hdr)

    cpu_slider = QSlider(Qt.Orientation.Horizontal)
    cpu_slider.setRange(1, 100)
    cpu_slider.setValue(int(ctrl.settings["cpu_percent"]))
    ml.addWidget(cpu_slider)

    scale_row = QHBoxLayout()
    for txt, al in (("%1", Qt.AlignmentFlag.AlignLeft), ("%50", Qt.AlignmentFlag.AlignCenter), ("%100", Qt.AlignmentFlag.AlignRight)):
        l = QLabel(txt)
        l.setObjectName("SmallMuted")
        scale_row.addWidget(l, 1, alignment=al)
    ml.addLayout(scale_row)

    def _on_cpu_change(v: int) -> None:
        lbl_cpu_pct.setText(f"%{v}")
        ctrl.update_settings(profile="CUSTOM", cpu_percent=v)

    cpu_slider.valueChanged.connect(_on_cpu_change)

    cr_row = QHBoxLayout()
    cr_row.setSpacing(16)
    max_cores = int(ctrl.capacity["cpu_cores"])
    max_ram = max(256, int(ctrl.capacity["total_ram_mb"] * 0.85))

    cores_row = QHBoxLayout()
    cores_row.setSpacing(6)
    lbl_c_t = QLabel("Çekirdek:")
    lbl_c_t.setObjectName("Muted")
    val_cores = QLabel(f"{ctrl.settings['cpu_cores']} / {max_cores}")
    val_cores.setObjectName("WhiteVal")
    b_c_minus = QPushButton("−")
    b_c_minus.setObjectName("MiniStep")
    b_c_plus = QPushButton("+")
    b_c_plus.setObjectName("MiniStep")
    cores_row.addWidget(lbl_c_t)
    cores_row.addWidget(val_cores)
    cores_row.addStretch(1)
    cores_row.addWidget(b_c_minus)
    cores_row.addWidget(b_c_plus)

    ram_row = QHBoxLayout()
    ram_row.setSpacing(6)
    lbl_r_t = QLabel("RAM sınırı:")
    lbl_r_t.setObjectName("Muted")
    val_ram = QLabel(f"{ctrl.settings['ram_limit_mb']} MB")
    val_ram.setObjectName("WhiteVal")
    b_r_minus = QPushButton("−")
    b_r_minus.setObjectName("MiniStep")
    b_r_plus = QPushButton("+")
    b_r_plus.setObjectName("MiniStep")
    ram_row.addWidget(lbl_r_t)
    ram_row.addWidget(val_ram)
    ram_row.addStretch(1)
    ram_row.addWidget(b_r_minus)
    ram_row.addWidget(b_r_plus)

    def _step_cores(delta: int) -> None:
        nv = max(1, min(max_cores, int(ctrl.settings["cpu_cores"]) + delta))
        if ctrl.update_settings(profile="CUSTOM", cpu_cores=nv).get("ok"):
            val_cores.setText(f"{nv} / {max_cores}")

    def _step_ram(delta: int) -> None:
        nv = max(128, min(max_ram, int(ctrl.settings["ram_limit_mb"]) + delta))
        if ctrl.update_settings(profile="CUSTOM", ram_limit_mb=nv).get("ok"):
            val_ram.setText(f"{nv} MB")

    b_c_minus.clicked.connect(lambda: _step_cores(-1))
    b_c_plus.clicked.connect(lambda: _step_cores(1))
    b_r_minus.clicked.connect(lambda: _step_ram(-128))
    b_r_plus.clicked.connect(lambda: _step_ram(128))

    cr_row.addLayout(cores_row, 1)
    cr_row.addLayout(ram_row, 1)
    ml.addLayout(cr_row)
    shell_lay.addWidget(mode_card)

    # === 4. COMPACT CÜZDAN BAĞLANTISI (2 OPTIONS ONLY: QR + MANUEL ADRES — wallet.txt REMOVED) ===
    wal_card = QFrame()
    wal_card.setObjectName("Card")
    wl = QVBoxLayout(wal_card)
    wl.setContentsMargins(13, 10, 13, 10)
    wl.setSpacing(7)

    wh = QHBoxLayout()
    wh.setSpacing(6)
    wh.addWidget(_icon_label("earnings", "#E6B84C", 16))
    lbl_wal_t = QLabel("Cüzdan bağlantısı")
    lbl_wal_t.setObjectName("CardTitle")
    lbl_wal_sub = QLabel("Cüzdan bağlı değil")
    lbl_wal_sub.setObjectName("Muted")
    wh.addWidget(lbl_wal_t)
    wh.addStretch(1)
    wh.addWidget(lbl_wal_sub)
    wl.addLayout(wh)

    tiles_row = QHBoxLayout()
    tiles_row.setSpacing(10)

    btn_qr = QPushButton("  QR ile bağlan")
    btn_qr.setObjectName("WalletTile")
    btn_qr.setIcon(_make_vector_icon("qr", "#60A5FA", 20))
    btn_qr.setIconSize(QSize(20, 20))
    btn_qr.setMinimumHeight(42)

    btn_man = QPushButton("  Manuel adres")
    btn_man.setObjectName("WalletTile")
    btn_man.setIcon(_make_vector_icon("keyboard", "#60A5FA", 20))
    btn_man.setIconSize(QSize(20, 20))
    btn_man.setMinimumHeight(42)

    tiles_row.addWidget(btn_qr, 1)
    tiles_row.addWidget(btn_man, 1)
    wl.addLayout(tiles_row)
    shell_lay.addWidget(wal_card)

    def _open_qr_modal() -> None:
        dlg = QDialog(win)
        dlg.setWindowTitle("CIDE Wallet — ISO/IEC 18004 QR Bağlantısı")
        dlg.setFixedSize(400, 440)
        dl = QVBoxLayout(dlg)
        dl.setContentsMargins(20, 18, 20, 18)
        dl.setSpacing(12)
        dl.addWidget(QLabel("CIDE Mobil Cüzdan ile QR Kodu Tarayın (180 sn · Tek Kullanımlık)"), alignment=Qt.AlignmentFlag.AlignCenter)
        qr_lbl = QLabel()
        qr_lbl.setStyleSheet("background-color: #FFFFFF; padding: 12px; border-radius: 12px;")
        dl.addWidget(qr_lbl, alignment=Qt.AlignmentFlag.AlignCenter)
        uri_lbl = QLabel("")
        uri_lbl.setObjectName("SmallMuted")
        uri_lbl.setWordWrap(True)
        dl.addWidget(uri_lbl)

        def _gen() -> None:
            sess = ctrl.wallet.create_qr_pairing_session(ttl_sec=180)
            q = generate_iso18004_qr(sess["qr_uri"], box_size=6, border=2)
            px = QPixmap()
            px.loadFromData(q["png_bytes"])
            qr_lbl.setPixmap(px.scaled(220, 220, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.FastTransformation))
            uri_lbl.setText(f"ISO-18004 v{q['qr_version']} · {sess['qr_uri']}")

        _gen()
        b_new = QPushButton("Yeni QR Üret")
        b_new.setObjectName("DialogPrimary")
        b_new.clicked.connect(_gen)
        dl.addWidget(b_new)
        dlg.exec()

    def _open_manual_modal() -> None:
        dlg = QDialog(win)
        dlg.setWindowTitle("Manuel Açık Adres Bağlantısı")
        dlg.setFixedSize(420, 180)
        dl = QVBoxLayout(dlg)
        dl.setContentsMargins(18, 16, 18, 16)
        dl.addWidget(QLabel("Yalnızca açık CIDE cüzdan adresinizi girin (Özel anahtar / seed yasaktır):"))
        inp = QLineEdit(ctrl.wallet.connected_address or "")
        inp.setPlaceholderText("cide_testnet_...")
        dl.addWidget(inp)
        btn_ok = QPushButton("Bağla")
        btn_ok.setObjectName("DialogPrimary")

        def _save() -> None:
            try:
                r = ctrl.wallet.connect_manual_address(wallet_address=inp.text(), chain_id=ctrl.chain_id)
                if r.get("ok"):
                    lbl_wal_sub.setText(f"Bağlı: {r['address']}")
                    dlg.accept()
            except Exception as exc:
                QMessageBox.warning(dlg, "Geçersiz Adres", str(exc))

        btn_ok.clicked.connect(_save)
        dl.addWidget(btn_ok)
        dlg.exec()

    btn_qr.clicked.connect(_open_qr_modal)
    btn_man.clicked.connect(_open_manual_modal)

    # === 5. COMPACT CANLI ÜRETİM PERFORMANSI + SIDE-BY-SIDE KESİNLEŞEN / BEKLEYEN ===
    perf_card = QFrame()
    perf_card.setObjectName("Card")
    pl = QVBoxLayout(perf_card)
    pl.setContentsMargins(13, 10, 13, 10)
    pl.setSpacing(6)

    lbl_perf_t = QLabel("Canlı üretim performansı")
    lbl_perf_t.setObjectName("CardTitle")
    pl.addWidget(lbl_perf_t)

    chart = CompactPerformanceChart()
    pl.addWidget(chart)

    # Side-by-side finalized & pending rewards (Item 15)
    rew_row = QHBoxLayout()
    rew_row.setSpacing(16)

    fin_box = QHBoxLayout()
    lbl_fin_t = QLabel("Kesinleşen kazanç")
    lbl_fin_t.setObjectName("Muted")
    val_fin = QLabel("0 CIDE")
    val_fin.setObjectName("EmeraldVal")
    fin_box.addWidget(lbl_fin_t)
    fin_box.addStretch(1)
    fin_box.addWidget(val_fin)

    pend_box = QHBoxLayout()
    lbl_pend_t = QLabel("Bekleyen kazanç")
    lbl_pend_t.setObjectName("Muted")
    val_pend = QLabel("0 CIDE")
    val_pend.setObjectName("WhiteVal")
    pend_box.addWidget(lbl_pend_t)
    pend_box.addStretch(1)
    pend_box.addWidget(val_pend)

    rew_row.addLayout(fin_box, 1)
    rew_row.addLayout(pend_box, 1)
    pl.addLayout(rew_row)
    shell_lay.addWidget(perf_card, 1)

    # === 6. ALWAYS-VISIBLE WIDE GREEN START / STOP BUTTON ===
    btn_main_action = QPushButton("  MADENCİLİĞİ BAŞLAT")
    btn_main_action.setObjectName("StartBig")
    btn_main_action.setIcon(_make_vector_icon("power", "#ECFDF5", 18))
    btn_main_action.setIconSize(QSize(18, 18))
    btn_main_action.setFixedHeight(44)
    shell_lay.addWidget(btn_main_action)

    lbl_footer = QLabel("CIDE Testnet · 225M Max · %70 PoW / %30 PoS · 10⁸ Atomic · MAINNET=BLOCKED")
    lbl_footer.setObjectName("SmallMuted")
    lbl_footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
    shell_lay.addWidget(lbl_footer)

    def _toggle_mining() -> None:
        if ctrl.metrics["state"] == "RUNNING":
            ctrl.stop()
            btn_main_action.setText("  MADENCİLİĞİ BAŞLAT")
            btn_main_action.setObjectName("StartBig")
        else:
            r = ctrl.start()
            if not r.get("ok"):
                QMessageBox.warning(win, "Başlatılamadı", str(r.get("error")))
                return
            btn_main_action.setText("  MADENCİLİĞİ DURDUR")
            btn_main_action.setObjectName("StopBig")
        btn_main_action.style().unpolish(btn_main_action)
        btn_main_action.style().polish(btn_main_action)

    btn_main_action.clicked.connect(_toggle_mining)

    # === 7. SETTINGS DIALOG (PRESERVED INTACT — ITEM 17) ===
    def _open_settings_dialog() -> None:
        dlg = QDialog(win)
        dlg.setWindowTitle("Ayarlar · 60 Dil · Tema · PoS Stake · Gelişmiş Teknik Loglar")
        dlg.resize(620, 520)
        dl = QVBoxLayout(dlg)
        tabs = QTabWidget()
        dl.addWidget(tabs, 1)

        t_gen = QWidget()
        gl = QGridLayout(t_gen)
        gl.setSpacing(12)

        gl.addWidget(QLabel("Dil (60 Yerel Dil):"), 0, 0)
        cb_lang = QComboBox()
        cb_lang.addItems(list(SUPPORTED_60_LOCALES))
        cb_lang.setCurrentText(str(ctrl.settings.get("locale", "tr")))
        gl.addWidget(cb_lang, 0, 1)

        gl.addWidget(QLabel("Tema (Koyu / Açık / Sistem):"), 1, 0)
        cb_theme = QComboBox()
        cb_theme.addItems(["DARK", "LIGHT", "SYSTEM"])
        cb_theme.setCurrentText(str(ctrl.settings.get("theme", "DARK")))
        gl.addWidget(cb_theme, 1, 1)

        gl.addWidget(QLabel("Güç Profili:"), 2, 0)
        cb_prof = QComboBox()
        cb_prof.addItems(["ECONOMIC", "BALANCED", "MAXIMUM", "CUSTOM"])
        cb_prof.setCurrentText(str(ctrl.settings.get("profile", "BALANCED")))
        gl.addWidget(cb_prof, 2, 1)

        gl.addWidget(QLabel("PoS Stake Miktarı (CPU'dan Bağımsız, CIDE):"), 3, 0)
        sp_pos = QSpinBox()
        sp_pos.setRange(0, 225_000_000)
        sp_pos.setSingleStep(1000)
        sp_pos.setValue(int(ctrl.settings.get("pos_stake_amount_cide", 0)))
        gl.addWidget(sp_pos, 3, 1)

        gl.addWidget(QLabel("Termal Sensör Durumu:"), 4, 0)
        t_txt = f"{ctrl.metrics['cpu_temp_c']} °C" if ctrl.metrics.get("thermal_sensor_available") else "Sensör Yok (Güvenli Mod)"
        gl.addWidget(QLabel(t_txt), 4, 1)

        btn_save = QPushButton("Ayarları Uygula")
        btn_save.setObjectName("DialogPrimary")

        def _apply_adv() -> None:
            ctrl.update_settings(locale=cb_lang.currentText(), theme=cb_theme.currentText())
            if cb_prof.currentText() != "CUSTOM":
                p = build_power_profile(cb_prof.currentText(), ctrl.capacity)
                ctrl.update_settings(profile=p["profile"], cpu_percent=p["cpu_percent"], cpu_cores=p["cpu_cores"], ram_limit_mb=p["ram_limit_mb"])
                cpu_slider.setValue(p["cpu_percent"])
                val_cores.setText(f"{p['cpu_cores']} / {max_cores}")
                val_ram.setText(f"{p['ram_limit_mb']} MB")
            ctrl.set_pos_stake_amount(sp_pos.value())
            app.setStyleSheet(_build_qss(cb_theme.currentText()))
            lbl_footer.setText(_s("disclaimer"))
            dlg.accept()

        btn_save.clicked.connect(_apply_adv)
        gl.addWidget(btn_save, 5, 0, 1, 2)
        tabs.addTab(t_gen, "Genel & PoS")

        t_log = QWidget()
        ll = QVBoxLayout(t_log)
        ll.addWidget(QLabel(f"Chain ID: {ctrl.chain_id} · AG6 C130-C131-C142 · 225M Max · 1M/Yıl · 3/4 Quorum"))
        txt_logs = QPlainTextEdit()
        txt_logs.setReadOnly(True)
        txt_logs.setPlainText("\n".join(ctrl.technical_logs[-120:]))
        ll.addWidget(txt_logs, 1)
        tabs.addTab(t_log, "Gelişmiş Teknik Loglar")

        dlg.exec()

    btn_gear.clicked.connect(_open_settings_dialog)

    app.setStyleSheet(_build_qss(str(ctrl.settings.get("theme", "DARK"))))

    def _refresh() -> None:
        m = ctrl.metrics
        ag6 = ctrl.reward_ledger.snapshot()
        hps = float(m["hashes_per_sec"])
        val_hr.setText(f"{hps:,.0f} H/s" if hps > 0 else "0 H/s")
        val_tot.setText(f"{ag6['total_earned_cide']:,} CIDE")
        if m["live_rpc_connected"]:
            val_net.setText(f"Bağlı (#{m['live_chain_height']})")
        else:
            val_net.setText("Bağlı değil")
        val_fin.setText(f"{ag6['finalized_rewards_cide']:,} CIDE")
        val_pend.setText(f"{ag6['pending_rewards_cide']:,} CIDE")
        chart.set_points(ctrl.hashrate_history)

    timer = QTimer(win)
    timer.timeout.connect(_refresh)
    timer.start(1000)
    _refresh()
    win.show()

    if screenshots_dir is not None:
        out_dir = Path(screenshots_dir)
        out_dir.mkdir(parents=True, exist_ok=True)

        def _capture() -> None:
            app.setStyleSheet(_build_qss("DARK"))
            win.resize(620, 680)
            app.processEvents()
            win.grab().save(str(out_dir / "01_cide_compact_620x680_dark.png"))

            # Verify 1366x720 (standard 1366x768 laptop usable area) zero-scroll fit!
            win.resize(1366, 720)
            app.processEvents()
            win.grab().save(str(out_dir / "02_cide_compact_1366x720_dark.png"))

            win.resize(620, 680)
            app.setStyleSheet(_build_qss("LIGHT"))
            app.processEvents()
            win.grab().save(str(out_dir / "03_cide_compact_620x680_light.png"))

            ctrl.stop()
            app.quit()

        QTimer.singleShot(350, _capture)

    app.exec()
    ctrl.stop()


def main() -> None:
    ap = argparse.ArgumentParser(description="CIDE MINING — Compact Premium PoW & PoS Manager (PySide6/Qt6)")
    ap.add_argument("--config-dir", default=str(Path.home() / ".cide_miner"))
    ap.add_argument("--headless-smoke", action="store_true")
    ap.add_argument("--capture-screenshots-dir", default="")
    ap.add_argument("--theme", default="")
    ap.add_argument("--version", action="store_true")
    args = ap.parse_args()

    if args.version:
        print(f"CIDE MINING — PoW & PoS Manager {APP_VERSION}")
        return
    if args.headless_smoke:
        ctrl = CIDEPoWPoSManagerController(config_dir=Path(args.config_dir))
        res_w = ctrl.wallet.connect_manual_address(
            wallet_address="cide1smoke00000000000000000000000000000001",
            chain_id=ctrl.chain_id,
        )
        assert res_w.get("ok"), f"wallet connect failed: {res_w}"
        assert ctrl.start()["ok"]
        time.sleep(0.35)
        st = ctrl.snapshot_status()
        assert ctrl.stop()["ok"]
        print(json.dumps(st, indent=2, sort_keys=True))
        return
    snap_dir = Path(args.capture_screenshots_dir) if args.capture_screenshots_dir else None
    run_gui(Path(args.config_dir), screenshots_dir=snap_dir, force_theme=args.theme or None)


if __name__ == "__main__":
    main()

