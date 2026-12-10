import numpy as np
from gnuradio import gr


class blk(gr.sync_block):
    """Coherent Doppler Compensator with Auto-Tracking and Manual Offset modes."""

    def __init__(self, samp_rate=240000.0, tracking_enable=1, manual_offset_hz=0.0):
        gr.sync_block.__init__(
            self,
            name='Doppler Compensator',
            in_sig=[np.complex64, np.float32],
            out_sig=[np.complex64],
        )
        self.samp_rate = float(samp_rate)
        self.tracking_enable = int(tracking_enable)
        self.manual_offset_hz = float(manual_offset_hz)
        self._phase = 0.0

    def work(self, input_items, output_items):
        in_rf = input_items[0]
        in_doppler = input_items[1]
        out_rf = output_items[0]

        n = len(in_rf)
        if n == 0:
            return 0

        sr = max(float(self.samp_rate), 1.0)
        if int(self.tracking_enable) == 1:
            f_corr = float(np.mean(in_doppler))
        else:
            f_corr = float(self.manual_offset_hz)

        dphi = -2.0 * np.pi * f_corr / sr
        phases = self._phase + dphi * np.arange(1, n + 1, dtype=np.float64)
        self._phase = float(phases[-1] % (2.0 * np.pi))

        out_rf[:] = (in_rf * np.exp(1j * phases)).astype(np.complex64)
        return n
