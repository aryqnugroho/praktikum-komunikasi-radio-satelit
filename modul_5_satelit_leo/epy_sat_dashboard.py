import math
import threading
import numpy as np
from gnuradio import gr

try:
    from PyQt5 import QtCore, QtGui, QtWidgets
    _HAS_QT = True
except Exception:
    _HAS_QT = False


if _HAS_QT:
    class _SatDashboardWidget(QtWidgets.QWidget):
        """Scientific Ground Station Dashboard for LEO Satellite Pass Monitoring."""

        def __init__(self, state_ref, lock_ref):
            super().__init__()
            self._state = state_ref
            self._lock = lock_ref
            self._s_curve_cache = None

            self.setWindowTitle("PENS Ground Station — LEO Satellite Link Monitor")
            self.resize(760, 490)
            self.setMinimumSize(680, 450)

            self._timer = QtCore.QTimer(self)
            self._timer.timeout.connect(self.update)
            self._timer.start(90)

        def closeEvent(self, event):
            self._timer.stop()
            event.accept()

        def _get_s_curve(self, alt_km, fc_mhz):
            key = (round(alt_km, 1), round(fc_mhz, 2))
            if self._s_curve_cache is not None and self._s_curve_cache[0] == key:
                return self._s_curve_cache[1]

            r_earth = 6371.0
            mu_earth = 398600.4418
            c_km = 299792.458
            r_orb = r_earth + max(alt_km, 200.0)
            w_orb = math.sqrt(mu_earth / r_orb) / r_orb
            psi_max = math.acos(r_earth / r_orb)

            pts = []
            max_dop = 1.0
            steps = 80
            for i in range(steps + 1):
                p_norm = -1.0 + 2.0 * (i / steps)
                psi = p_norm * psi_max
                slant = math.sqrt(
                    r_earth * r_earth + r_orb * r_orb - 2.0 * r_earth * r_orb * math.cos(psi)
                )
                v_rad = (r_earth * r_orb * w_orb * math.sin(psi)) / slant
                f_d = -(v_rad / c_km) * (fc_mhz * 1e6)
                max_dop = max(max_dop, abs(f_d))
                pts.append((p_norm, f_d))

            self._s_curve_cache = (key, (pts, max_dop))
            return pts, max_dop

        def _draw_panel_header(self, p, rect, title_text, right_text=None):
            hdr_h = 26
            p.setFont(QtGui.QFont("Segoe UI", 8, QtGui.QFont.Bold))
            p.setPen(QtGui.QColor("#475569"))
            p.drawText(
                QtCore.QRect(rect.left() + 12, rect.top(), rect.width() - 24, hdr_h),
                QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter,
                title_text,
            )
            if right_text:
                p.setFont(QtGui.QFont("Consolas", 8))
                p.setPen(QtGui.QColor("#64748B"))
                p.drawText(
                    QtCore.QRect(rect.left() + 12, rect.top(), rect.width() - 24, hdr_h),
                    QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter,
                    right_text,
                )
            p.setPen(QtGui.QPen(QtGui.QColor("#E2E8F0"), 1))
            p.drawLine(rect.left() + 1, rect.top() + hdr_h, rect.right() - 1, rect.top() + hdr_h)
            return hdr_h

        def paintEvent(self, event):
            with self._lock:
                st = dict(self._state)

            p = QtGui.QPainter(self)
            p.setRenderHint(QtGui.QPainter.Antialiasing)

            w = self.width()
            h = self.height()

            # Neutral laboratory light surface
            p.fillRect(0, 0, w, h, QtGui.QColor("#F4F6F8"))

            fc_mhz = max(float(st["fc_mhz"]), 1.0)
            alt_km = max(float(st["orbit_km"]), 200.0)
            rain_db = max(float(st["rain_db"]), 0.0)
            noise_amp = float(st["noise_amp"])
            rms_val = float(st["rms"])
            doppler_hz = float(st["doppler_hz"])
            elev_deg = float(st["elev_deg"])

            r_earth = 6371.0
            c_km = 299792.458
            r_orb = r_earth + alt_km
            el_rad = math.radians(max(elev_deg, 0.0))

            if elev_deg < 0.0:
                slant_km = 0.0
                fspl_db = 0.0
                rain_loss_db = 0.0
                snr_db = -30.0
                v_radial_kms = 0.0
                status_text = "LOS · BELOW HORIZON"
                status_col = QtGui.QColor("#B91C1C")
            else:
                slant_km = -r_earth * math.sin(el_rad) + math.sqrt(
                    (r_earth * math.sin(el_rad)) ** 2 + 2.0 * r_earth * alt_km + alt_km ** 2
                )
                fspl_db = 20.0 * math.log10(max(slant_km, 1.0)) + 20.0 * math.log10(fc_mhz) + 32.45
                alpha_rain = 0.15 if fc_mhz < 250.0 else (0.40 if fc_mhz < 1000.0 else 1.00)
                rain_loss_db = min((rain_db * alpha_rain) / math.sin(math.radians(max(elev_deg, 5.0))), 30.0)
                v_radial_kms = -(doppler_hz / (fc_mhz * 1e6)) * c_km

                n_floor = max(noise_amp * 0.35, 1e-4)
                sig_est = max(rms_val, 1e-5)
                snr_db = max(-20.0, min(45.0, 20.0 * math.log10(sig_est / n_floor)))

                if snr_db >= 8.0:
                    status_text = "AOS · LOCKED"
                    status_col = QtGui.QColor("#15803D")
                else:
                    status_text = "AOS · DEGRADED"
                    status_col = QtGui.QColor("#B45309")

            if fc_mhz < 250.0:
                band_str = f"VHF {fc_mhz:.1f} MHz"
            elif fc_mhz < 1000.0:
                band_str = f"UHF {fc_mhz:.1f} MHz"
            else:
                band_str = f"S-Band {fc_mhz / 1000.0:.2f} GHz"

            # ---------------- Top Instrument Header Bar ----------------
            header_h = 42
            p.fillRect(0, 0, w, header_h, QtGui.QColor("#FFFFFF"))
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
            p.drawLine(0, header_h, w, header_h)

            p.setFont(QtGui.QFont("Segoe UI", 10, QtGui.QFont.Bold))
            p.setPen(QtGui.QColor("#0F172A"))
            p.drawText(14, 26, "PENS Ground Station — LEO Pass & Link Monitor")

            # Inline metadata + crisp status dot (no pill bubbles)
            p.setFont(QtGui.QFont("Segoe UI", 8, QtGui.QFont.Bold))
            fm_status = QtGui.QFontMetrics(p.font())
            st_w = fm_status.horizontalAdvance(status_text)
            st_x = w - 16 - st_w
            p.setPen(status_col)
            p.drawText(st_x, 25, status_text)

            dot_x = st_x - 14
            dot_y = 17
            p.setBrush(status_col)
            p.setPen(QtCore.Qt.NoPen)
            p.drawEllipse(dot_x, dot_y, 8, 8)

            sep_x = dot_x - 12
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
            p.drawLine(sep_x, 12, sep_x, 30)

            band_label = f"Band: {band_str}"
            p.setFont(QtGui.QFont("Segoe UI", 8))
            p.setPen(QtGui.QColor("#334155"))
            bm_w = QtGui.QFontMetrics(p.font()).horizontalAdvance(band_label)
            p.drawText(sep_x - 12 - bm_w, 25, band_label)

            # ---------------- Main Grid Layout ----------------
            pad = 12
            gap = 10
            left_w = int((w - 2 * pad - gap) * 0.58)
            right_w = w - 2 * pad - gap - left_w
            content_y = header_h + pad
            content_h = h - content_y - pad

            geom_h = int((content_h - gap) * 0.65)
            dopp_h = content_h - gap - geom_h

            geom_rect = QtCore.QRect(pad, content_y, left_w, geom_h)
            dopp_rect = QtCore.QRect(pad, content_y + geom_h + gap, left_w, dopp_h)
            tel_rect = QtCore.QRect(pad + left_w + gap, content_y, right_w, content_h)

            # ---------------- Panel 1: Pass Geometry Protractor ----------------
            p.setBrush(QtGui.QColor("#FFFFFF"))
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
            p.drawRoundedRect(geom_rect, 2, 2)

            rain_note = f"Rain (Zenith): {rain_db:.1f} dB" if rain_db > 0.0 else "Clear Sky"
            hdr1 = self._draw_panel_header(p, geom_rect, "PASS GEOMETRY (AZ-EL CROSS-SECTION)", rain_note)

            plot1 = geom_rect.adjusted(10, hdr1 + 8, -10, -10)
            p.save()
            p.setClipRect(plot1)

            gs_x = plot1.center().x()
            gs_y = plot1.bottom() - 26
            arc_r = min((plot1.width() - 48) * 0.48, plot1.height() - 44)
            arc_r = max(arc_r, 60.0)

            # Subtle tropospheric band tint when rain_db > 0
            if rain_db > 0.1:
                band_r = int(arc_r * 1.03)
                p.setBrush(QtGui.QColor(219, 234, 254, 110))
                p.setPen(QtCore.Qt.NoPen)
                p.drawPie(
                    int(gs_x - band_r), int(gs_y - band_r),
                    2 * band_r, 2 * band_r,
                    0, 22 * 16,
                )
                p.drawPie(
                    int(gs_x - band_r), int(gs_y - band_r),
                    2 * band_r, 2 * band_r,
                    158 * 16, 22 * 16,
                )

            # Radial elevation spokes every 30 deg (0, 30, 60, 90, 120, 150, 180)
            spoke_pen = QtGui.QPen(QtGui.QColor("#E2E8F0"), 1)
            p.setFont(QtGui.QFont("Consolas", 7))
            for deg_screen, lbl in [
                (180, "0° W"),
                (150, "30°"),
                (120, "60°"),
                (90, "90°"),
                (60, "60°"),
                (30, "30°"),
                (0, "0° E"),
            ]:
                rad = math.radians(deg_screen)
                x2 = int(gs_x + arc_r * math.cos(rad))
                y2 = int(gs_y - arc_r * math.sin(rad))
                p.setPen(spoke_pen)
                p.drawLine(gs_x, gs_y, x2, y2)

                # Label slightly outside outer orbital arc
                lx = int(gs_x + (arc_r + 14) * math.cos(rad))
                ly = int(gs_y - (arc_r + 13) * math.sin(rad))
                p.setPen(QtGui.QColor("#64748B"))
                if deg_screen == 180:
                    p.drawText(int(gs_x - arc_r - 22), gs_y + 13, lbl)
                elif deg_screen == 0:
                    p.drawText(int(gs_x + arc_r - 2), gs_y + 13, lbl)
                else:
                    p.drawText(
                        QtCore.QRect(lx - 18, ly - 8, 36, 16),
                        QtCore.Qt.AlignCenter,
                        lbl,
                    )

            # Inner reference arc (55% radius, purely geometric)
            inner_r = int(arc_r * 0.55)
            p.setPen(QtGui.QPen(QtGui.QColor("#E2E8F0"), 1, QtCore.Qt.DashLine))
            p.setBrush(QtCore.Qt.NoBrush)
            p.drawArc(gs_x - inner_r, gs_y - inner_r, 2 * inner_r, 2 * inner_r, 0, 180 * 16)

            # Outer orbital trajectory arc
            outer_r = int(arc_r)
            p.setPen(QtGui.QPen(QtGui.QColor("#94A3B8"), 1.2, QtCore.Qt.DashLine))
            p.drawArc(gs_x - outer_r, gs_y - outer_r, 2 * outer_r, 2 * outer_r, 0, 180 * 16)

            # Local horizon baseline
            p.setPen(QtGui.QPen(QtGui.QColor("#334155"), 1.3))
            p.drawLine(int(gs_x - arc_r - 18), gs_y, int(gs_x + arc_r + 18), gs_y)

            # Ground station minimalist tripod/dish icon
            p.setPen(QtGui.QPen(QtGui.QColor("#0F172A"), 1.5))
            p.drawLine(gs_x, gs_y, gs_x - 4, gs_y + 6)
            p.drawLine(gs_x, gs_y, gs_x + 4, gs_y + 6)
            p.drawLine(gs_x, gs_y, gs_x, gs_y - 7)
            p.drawArc(gs_x - 6, gs_y - 13, 12, 9, 205 * 16, 130 * 16)

            p.setFont(QtGui.QFont("Segoe UI", 8))
            p.setPen(QtGui.QColor("#334155"))
            p.drawText(
                QtCore.QRect(gs_x - 70, gs_y + 6, 140, 16),
                QtCore.Qt.AlignCenter,
                "GS: PENS Surabaya",
            )

            # Sky angle mapping: 180 deg (West) -> 90 deg (Zenith) -> 0 deg (East)
            if elev_deg >= 0.0:
                if doppler_hz >= 0.0:
                    sky_angle_deg = 180.0 - elev_deg
                else:
                    sky_angle_deg = elev_deg

                # Traversed arc from West (180 deg) to sky_angle_deg
                span_deg = 180.0 - sky_angle_deg
                p.setPen(QtGui.QPen(QtGui.QColor("#1D4ED8"), 2.0))
                p.setBrush(QtCore.Qt.NoBrush)
                p.drawArc(
                    gs_x - outer_r, gs_y - outer_r,
                    2 * outer_r, 2 * outer_r,
                    int(sky_angle_deg * 16), int(span_deg * 16),
                )

                sat_rad = math.radians(sky_angle_deg)
                sat_x = int(gs_x + outer_r * math.cos(sat_rad))
                sat_y = int(gs_y - outer_r * math.sin(sat_rad))

                # Slant-range RF link vector
                p.setPen(QtGui.QPen(status_col, 1.5, QtCore.Qt.SolidLine))
                p.drawLine(gs_x, gs_y - 7, sat_x, sat_y)

                # Small elevation angle arc at GS origin
                el_arc_r = 24
                p.setPen(QtGui.QPen(QtGui.QColor("#475569"), 1.0))
                if sky_angle_deg >= 90.0:
                    p.drawArc(
                        gs_x - el_arc_r, gs_y - el_arc_r,
                        2 * el_arc_r, 2 * el_arc_r,
                        int(sky_angle_deg * 16), int((180.0 - sky_angle_deg) * 16),
                    )
                else:
                    p.drawArc(
                        gs_x - el_arc_r, gs_y - el_arc_r,
                        2 * el_arc_r, 2 * el_arc_r,
                        0, int(sky_angle_deg * 16),
                    )

                # Crisp geometric satellite symbol (small precision reticle + dark wings)
                p.setBrush(QtGui.QColor("#1E3A8A"))
                p.setPen(QtGui.QPen(QtGui.QColor("#0F172A"), 1))
                p.drawRect(sat_x - 13, sat_y - 2, 7, 4)
                p.drawRect(sat_x + 6, sat_y - 2, 7, 4)
                p.setBrush(QtGui.QColor("#1D4ED8"))
                p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), 1.2))
                p.drawEllipse(sat_x - 4, sat_y - 4, 8, 8)

                # Non-overlapping coordinate callout clamped inside plot1
                callout = f"El {elev_deg:.1f}° · {slant_km:.0f} km"
                p.setFont(QtGui.QFont("Consolas", 8, QtGui.QFont.Bold))
                cw = QtGui.QFontMetrics(p.font()).horizontalAdvance(callout) + 10
                ch = 18

                # Place callout toward upper-center relative to satellite so it never hits edges
                if sat_x <= gs_x:
                    cx = sat_x + 14
                else:
                    cx = sat_x - cw - 14
                cy = sat_y - 22
                cx = max(plot1.left() + 4, min(plot1.right() - cw - 4, cx))
                cy = max(plot1.top() + 2, min(gs_y - ch - 6, cy))

                p.setBrush(QtGui.QColor(255, 255, 255, 235))
                p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
                p.drawRoundedRect(cx, cy, cw, ch, 2, 2)
                p.setPen(QtGui.QColor("#0F172A"))
                p.drawText(QtCore.QRect(cx, cy, cw, ch), QtCore.Qt.AlignCenter, callout)
            else:
                p.setFont(QtGui.QFont("Segoe UI", 8))
                p.setPen(QtGui.QColor("#64748B"))
                p.drawText(
                    QtCore.QRect(plot1.left(), plot1.top() + int(plot1.height() * 0.25), plot1.width(), 22),
                    QtCore.Qt.AlignCenter,
                    "Satellite below local horizon (LOS) — Awaiting AOS",
                )

            p.restore()

            # ---------------- Panel 2: Doppler S-Curve Profile ----------------
            p.setBrush(QtGui.QColor("#FFFFFF"))
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
            p.drawRoundedRect(dopp_rect, 2, 2)

            pts, max_dop = self._get_s_curve(alt_km, fc_mhz)
            max_khz = max_dop / 1000.0
            hdr2 = self._draw_panel_header(p, dopp_rect, "DOPPLER SHIFT PROFILE (S-CURVE)", f"±{max_khz:.2f} kHz")

            gp = dopp_rect.adjusted(44, hdr2 + 10, -14, -22)
            # Zero axis + TCA center axis
            mid_y = gp.center().y()
            mid_x = gp.center().x()

            p.setPen(QtGui.QPen(QtGui.QColor("#E2E8F0"), 1))
            p.drawRect(gp)
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1, QtCore.Qt.DashLine))
            p.drawLine(gp.left(), mid_y, gp.right(), mid_y)
            p.drawLine(mid_x, gp.top(), mid_x, gp.bottom())

            # Y-axis labels (+f_max, 0, -f_max)
            p.setFont(QtGui.QFont("Consolas", 7))
            p.setPen(QtGui.QColor("#64748B"))
            p.drawText(QtCore.QRect(dopp_rect.left() + 2, gp.top() - 6, 38, 12), QtCore.Qt.AlignRight, f"+{max_khz:.1f}k")
            p.drawText(QtCore.QRect(dopp_rect.left() + 2, mid_y - 6, 38, 12), QtCore.Qt.AlignRight, "0 Hz")
            p.drawText(QtCore.QRect(dopp_rect.left() + 2, gp.bottom() - 6, 38, 12), QtCore.Qt.AlignRight, f"-{max_khz:.1f}k")

            # X-axis labels
            p.drawText(QtCore.QRect(gp.left(), gp.bottom() + 3, 54, 14), QtCore.Qt.AlignLeft, "AOS (W)")
            p.drawText(QtCore.QRect(mid_x - 30, gp.bottom() + 3, 60, 14), QtCore.Qt.AlignCenter, "TCA (90°)")
            p.drawText(QtCore.QRect(gp.right() - 54, gp.bottom() + 3, 54, 14), QtCore.Qt.AlignRight, "LOS (E)")

            # Plot S-curve path
            path = QtGui.QPainterPath()
            for idx, (pn, fd) in enumerate(pts):
                px = gp.left() + ((pn + 1.0) * 0.5) * gp.width()
                py = mid_y - (fd / max_dop) * (gp.height() * 0.44)
                if idx == 0:
                    path.moveTo(px, py)
                else:
                    path.lineTo(px, py)
            p.setPen(QtGui.QPen(QtGui.QColor("#64748B"), 1.3))
            p.setBrush(QtCore.Qt.NoBrush)
            p.drawPath(path)

            # Live operating point on S-curve
            if elev_deg >= 0.0:
                psi_max = math.acos(r_earth / r_orb)
                cos_psi = max(-1.0, min(1.0, (r_earth * (math.cos(el_rad) ** 2) + math.sin(el_rad) * math.sqrt(r_orb * r_orb - (r_earth * math.cos(el_rad)) ** 2)) / r_orb))
                psi_now = math.acos(cos_psi)
                p_est = (psi_now / psi_max) if psi_max > 0 else 0.0
                if doppler_hz >= 0.0:
                    p_est = -p_est
                cur_x = gp.left() + ((p_est + 1.0) * 0.5) * gp.width()
                cur_y = mid_y - (doppler_hz / max_dop) * (gp.height() * 0.44)

                p.setPen(QtGui.QPen(QtGui.QColor("#93C5FD"), 1, QtCore.Qt.DotLine))
                p.drawLine(int(cur_x), gp.top(), int(cur_x), gp.bottom())
                p.drawLine(gp.left(), int(cur_y), gp.right(), int(cur_y))

                p.setBrush(QtGui.QColor("#1D4ED8"))
                p.setPen(QtGui.QPen(QtGui.QColor("#FFFFFF"), 1.2))
                p.drawEllipse(QtCore.QPointF(cur_x, cur_y), 4.0, 4.0)

            # ---------------- Panel 3: Structured Engineering Telemetry ----------------
            p.setBrush(QtGui.QColor("#FFFFFF"))
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
            p.drawRoundedRect(tel_rect, 2, 2)

            hdr3 = self._draw_panel_header(p, tel_rect, "LINK TELEMETRY READOUT", "LIVE")

            if elev_deg < 0.0:
                dop_str = "0.0 Hz (LOS)"
                vrad_str = "---"
                el_str = "LOS (< 0°)"
                rng_str = "---"
                fspl_str = "---"
                snr_str = "LOS"
                snr_val_col = QtGui.QColor("#B91C1C")
            else:
                el_str = f"{elev_deg:.1f}°"
                rng_str = f"{slant_km:.1f} km"
                fspl_str = f"{fspl_db:.2f} dB"
                snr_str = f"{snr_db:+.1f} dB"
                snr_val_col = status_col
                if abs(doppler_hz) >= 1000.0:
                    tag = "Approach" if doppler_hz > 0 else "Recede"
                    dop_str = f"{doppler_hz / 1000.0:+.2f} kHz ({tag})"
                else:
                    tag = "Approach" if doppler_hz > 0 else ("Recede" if doppler_hz < 0 else "TCA")
                    dop_str = f"{doppler_hz:+.1f} Hz ({tag})"
                vrad_str = f"{v_radial_kms:+.2f} km/s"

            y_cur = tel_rect.top() + hdr3 + 18

            def draw_group(title_grp, rows_list, y_start):
                p.setFont(QtGui.QFont("Segoe UI", 7, QtGui.QFont.Bold))
                p.setPen(QtGui.QColor("#1D4ED8"))
                p.drawText(tel_rect.left() + 14, y_start, title_grp)
                p.setPen(QtGui.QPen(QtGui.QColor("#E2E8F0"), 1))
                p.drawLine(tel_rect.left() + 14, y_start + 5, tel_rect.right() - 14, y_start + 5)

                yy = y_start + 24
                step = 26
                for idx_r, (lbl, val, val_col) in enumerate(rows_list):
                    p.setFont(QtGui.QFont("Segoe UI", 8))
                    p.setPen(QtGui.QColor("#475569"))
                    p.drawText(tel_rect.left() + 14, yy, lbl)

                    p.setFont(QtGui.QFont("Consolas", 9, QtGui.QFont.Bold))
                    p.setPen(val_col if val_col is not None else QtGui.QColor("#0F172A"))
                    p.drawText(
                        QtCore.QRect(tel_rect.left() + 14, yy - 13, tel_rect.width() - 28, 18),
                        QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter,
                        val,
                    )
                    if idx_r < len(rows_list) - 1:
                        p.setPen(QtGui.QPen(QtGui.QColor("#F1F5F9"), 1))
                        p.drawLine(tel_rect.left() + 14, yy + 8, tel_rect.right() - 14, yy + 8)
                    yy += step
                return yy

            y_next = draw_group(
                "ORBITAL GEOMETRY",
                [
                    ("Orbit Altitude", f"{alt_km:.0f} km", None),
                    ("Elevation Angle", el_str, None),
                    ("Slant Range", rng_str, None),
                    ("Radial Velocity", vrad_str, None),
                ],
                y_cur,
            )

            draw_group(
                "RF LINK BUDGET",
                [
                    ("Doppler Shift", dop_str, None),
                    ("Free-Space Path Loss", fspl_str, None),
                    ("Slant Rain Loss", f"{rain_loss_db:.2f} dB", None),
                    ("RX Baseband RMS", f"{rms_val:.4f} V", None),
                    ("Estimated SNR", snr_str, snr_val_col),
                ],
                y_next + 10,
            )

            # Precision Linear SNR Scale at bottom of telemetry panel
            bar_x = tel_rect.left() + 14
            bar_w = tel_rect.width() - 28
            bar_y = tel_rect.bottom() - 36
            bar_h = 8

            p.setFont(QtGui.QFont("Segoe UI", 7, QtGui.QFont.Bold))
            p.setPen(QtGui.QColor("#475569"))
            p.drawText(bar_x, bar_y - 7, "ESTIMATED SNR SCALE (dB)")

            p.setBrush(QtGui.QColor("#E2E8F0"))
            p.setPen(QtGui.QPen(QtGui.QColor("#CBD5E1"), 1))
            p.drawRect(bar_x, bar_y, bar_w, bar_h)

            if elev_deg >= 0.0:
                fill_frac = max(0.0, min(1.0, (snr_db + 10.0) / 45.0))
                fill_w = max(1, int((bar_w - 2) * fill_frac))
                p.setBrush(status_col)
                p.setPen(QtCore.Qt.NoPen)
                p.drawRect(bar_x + 1, bar_y + 1, fill_w, bar_h - 2)

            # Lock threshold reference tick at +8 dB -> frac = 18/45 = 0.40
            lock_x = int(bar_x + bar_w * ((8.0 + 10.0) / 45.0))
            p.setPen(QtGui.QPen(QtGui.QColor("#0F172A"), 1.5))
            p.drawLine(lock_x, bar_y - 2, lock_x, bar_y + bar_h + 2)

            # Tick labels (-10, 0, +8, +20, +35)
            p.setFont(QtGui.QFont("Consolas", 7))
            for val_db, lbl_t in [(-10, "-10"), (0, "0"), (8, "+8"), (20, "+20"), (35, "+35")]:
                tx = int(bar_x + bar_w * ((val_db + 10.0) / 45.0))
                p.setPen(QtGui.QPen(QtGui.QColor("#94A3B8"), 1))
                p.drawLine(tx, bar_y + bar_h, tx, bar_y + bar_h + 3)
                p.setPen(QtGui.QColor("#0F172A") if val_db == 8 else QtGui.QColor("#64748B"))
                p.drawText(QtCore.QRect(tx - 14, bar_y + bar_h + 4, 28, 12), QtCore.Qt.AlignCenter, lbl_t)


class blk(gr.sync_block):
    """Visual Ground Station Dashboard (PyQt5 QWidget) for LEO Satellite Monitoring."""

    def __init__(self, fc_mhz=145.8, orbit_km=550.0, rain_db=0.0, noise_amp=0.05):
        gr.sync_block.__init__(
            self,
            name='Satellite Ground Station Dashboard',
            in_sig=[np.float32, np.float32, np.float32],
            out_sig=None,
        )
        self.fc_mhz = float(fc_mhz)
        self.orbit_km = float(orbit_km)
        self.rain_db = float(rain_db)
        self.noise_amp = float(noise_amp)

        self._lock = threading.Lock()
        self._state = {
            "fc_mhz": self.fc_mhz,
            "orbit_km": self.orbit_km,
            "rain_db": self.rain_db,
            "noise_amp": self.noise_amp,
            "rms": 0.0,
            "doppler_hz": 0.0,
            "elev_deg": 0.0,
        }
        self._win = None
        if _HAS_QT and QtWidgets.QApplication.instance() is not None:
            self._win = _SatDashboardWidget(self._state, self._lock)
            self._win.show()

    def work(self, input_items, output_items):
        rms_arr = input_items[0]
        dop_arr = input_items[1]
        el_arr = input_items[2]
        n = len(rms_arr)
        if n > 0:
            rms_v = float(np.mean(rms_arr))
            dop_v = float(np.mean(dop_arr))
            el_v = float(np.mean(el_arr))
            with self._lock:
                self._state["fc_mhz"] = float(self.fc_mhz)
                self._state["orbit_km"] = float(self.orbit_km)
                self._state["rain_db"] = float(self.rain_db)
                self._state["noise_amp"] = float(self.noise_amp)
                self._state["rms"] = rms_v
                self._state["doppler_hz"] = dop_v
                self._state["elev_deg"] = el_v
        return n

    def stop(self):
        if _HAS_QT and self._win is not None:
            try:
                QtCore.QMetaObject.invokeMethod(
                    self._win, "close", QtCore.Qt.QueuedConnection
                )
            except Exception:
                pass
        return True
