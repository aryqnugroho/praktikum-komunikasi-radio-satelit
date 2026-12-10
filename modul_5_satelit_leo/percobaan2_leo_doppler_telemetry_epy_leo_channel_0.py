import math
import numpy as np
from gnuradio import gr


class blk(gr.sync_block):
    """LEO Satellite Channel: Doppler Shift, Slant-Range FSPL, Rain Fade & AOS/LOS Gate."""

    def __init__(
        self,
        samp_rate=240000.0,
        fc_mhz=145.8,
        orbit_km=550.0,
        auto_pass=1,
        pass_pos=0.0,
        pass_duration=30.0,
        rain_db=0.0,
    ):
        gr.sync_block.__init__(
            self,
            name='LEO Satellite Channel',
            in_sig=[np.complex64],
            out_sig=[np.complex64, np.float32, np.float32],
        )
        self.samp_rate = float(samp_rate)
        self.fc_mhz = float(fc_mhz)
        self.orbit_km = float(orbit_km)
        self.auto_pass = int(auto_pass)
        self.pass_pos = float(pass_pos)
        self.pass_duration = float(pass_duration)
        self.rain_db = float(rain_db)

        self._phase = 0.0
        self._sim_time = 0.0

    def work(self, input_items, output_items):
        in_rf = input_items[0]
        out_rf = output_items[0]
        out_doppler = output_items[1]
        out_elev = output_items[2]

        n = len(in_rf)
        if n == 0:
            return 0

        sr = max(float(self.samp_rate), 1.0)
        fc_mhz = max(float(self.fc_mhz), 1.0)
        alt_km = max(float(self.orbit_km), 200.0)

        r_earth = 6371.0
        mu_earth = 398600.4418
        c_km = 299792.458

        r_orb = r_earth + alt_km
        v_orb = math.sqrt(mu_earth / r_orb)
        w_orb = v_orb / r_orb
        psi_max = math.acos(r_earth / r_orb)

        if int(self.auto_pass) == 1:
            dur = max(float(self.pass_duration), 5.0)
            self._sim_time += n / sr
            cycle = (self._sim_time % dur) / dur
            p = -1.12 + 2.24 * cycle
        else:
            p = float(self.pass_pos)

        if abs(p) > 1.0:
            elev_deg = -10.0
            doppler_hz = 0.0
            out_rf[:] = 0.0 + 0.0j
        else:
            psi = p * psi_max
            slant_km = math.sqrt(
                r_earth * r_earth + r_orb * r_orb - 2.0 * r_earth * r_orb * math.cos(psi)
            )
            sin_el = max(-1.0, min(1.0, (r_orb * math.cos(psi) - r_earth) / slant_km))
            elev_deg = math.degrees(math.asin(sin_el))

            v_radial = (r_earth * r_orb * w_orb * math.sin(psi)) / slant_km
            doppler_hz = -(v_radial / c_km) * (fc_mhz * 1e6)

            fspl_db = 20.0 * math.log10(slant_km) + 20.0 * math.log10(fc_mhz) + 32.45
            fspl_zenith = 20.0 * math.log10(alt_km) + 20.0 * math.log10(fc_mhz) + 32.45
            delta_fspl = max(0.0, fspl_db - fspl_zenith)

            if fc_mhz < 250.0:
                alpha_rain = 0.15
            elif fc_mhz < 1000.0:
                alpha_rain = 0.40
            else:
                alpha_rain = 1.00

            rain_loss = (max(float(self.rain_db), 0.0) * alpha_rain) / math.sin(
                math.radians(max(elev_deg, 5.0))
            )
            rain_loss = min(rain_loss, 30.0)

            total_extra_loss = delta_fspl + rain_loss
            gain = 10.0 ** (-total_extra_loss / 20.0)

            dphi = 2.0 * np.pi * doppler_hz / sr
            phases = self._phase + dphi * np.arange(1, n + 1, dtype=np.float64)
            self._phase = float(phases[-1] % (2.0 * np.pi))

            out_rf[:] = (in_rf * (gain * np.exp(1j * phases))).astype(np.complex64)

        out_doppler[:] = np.float32(doppler_hz)
        out_elev[:] = np.float32(elev_deg)
        return n
