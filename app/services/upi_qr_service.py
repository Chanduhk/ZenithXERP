"""UPI payment payload and QR image generation."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from urllib.parse import urlencode

from reportlab.graphics import renderPM
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing

from app.config.app_config import AppConfig


class UPIQRCodeService:
    """Creates stable UPI payment links and locally cached QR previews."""

    def build_payload(self, upi_id: str, payee_name: str, amount: float, reference: str) -> str:
        if not upi_id:
            return ""
        return "upi://pay?" + urlencode(
            {
                "pa": upi_id,
                "pn": payee_name,
                "am": f"{max(amount, 0.0):.2f}",
                "cu": "INR",
                "tn": reference,
            }
        )

    def generate_png(self, payload: str) -> str | None:
        """Return a PNG path for a payload, or ``None`` when UPI is not configured."""
        if not payload:
            return None
        output_dir = AppConfig.get_instance().paths.temp_dir / "upi_qr"
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{sha256(payload.encode('utf-8')).hexdigest()}.png"
        if output_path.exists():
            return str(output_path)

        widget = QrCodeWidget(payload)
        bounds = widget.getBounds()
        size = 160
        drawing = Drawing(size, size, transform=[size / (bounds[2] - bounds[0]), 0, 0, size / (bounds[3] - bounds[1]), 0, 0])
        drawing.add(widget)
        renderPM.drawToFile(drawing, str(output_path), fmt="PNG")
        return str(output_path)
