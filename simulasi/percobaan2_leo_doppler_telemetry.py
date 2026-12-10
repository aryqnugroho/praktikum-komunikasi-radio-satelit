#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: Modul 5 - Percobaan 2: Auto-Doppler Tracking & Dual-Service Satelit LEO (WBFM + BPSK/QPSK)
# Author: Praktikum Sistem Komunikasi Radio & Satelit - PENS
# Description: Modul 5 - Percobaan 2: Auto-Doppler Tracking & Dual-Service Satelit LEO (WBFM + BPSK/QPSK)
# GNU Radio version: 3.10.12.0

from PyQt5 import Qt
from gnuradio import qtgui
from PyQt5 import QtCore
from PyQt5.QtCore import QObject, pyqtSlot
from gnuradio import analog
from gnuradio import audio
from gnuradio import blocks
import numpy
from gnuradio import digital
from gnuradio import filter
from gnuradio.filter import firdes
from gnuradio import gr
from gnuradio.fft import window
import sys
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
import percobaan2_leo_doppler_telemetry_epy_doppler_comp_0 as epy_doppler_comp_0  # embedded python block
import percobaan2_leo_doppler_telemetry_epy_leo_channel_0 as epy_leo_channel_0  # embedded python block
import percobaan2_leo_doppler_telemetry_epy_sat_dashboard_0 as epy_sat_dashboard_0  # embedded python block
import sip
import threading



class percobaan2_leo_doppler_telemetry(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "Modul 5 - Percobaan 2: Auto-Doppler Tracking & Dual-Service Satelit LEO (WBFM + BPSK/QPSK)", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("Modul 5 - Percobaan 2: Auto-Doppler Tracking & Dual-Service Satelit LEO (WBFM + BPSK/QPSK)")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("gnuradio/flowgraphs", "percobaan2_leo_doppler_telemetry")

        try:
            geometry = self.settings.value("geometry")
            if geometry:
                self.restoreGeometry(geometry)
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)
        self.flowgraph_started = threading.Event()

        ##################################################
        # Variables
        ##################################################
        self.volume = volume = 0.25
        self.tracking_enable = tracking_enable = 0
        self.samp_rate = samp_rate = 240000
        self.rain_db = rain_db = 0.0
        self.pass_pos = pass_pos = 0.0
        self.noise_amp = noise_amp = 0.05
        self.mod_scheme = mod_scheme = [-0.7071-0.7071j, -0.7071+0.7071j, 0.7071-0.7071j, 0.7071+0.7071j]
        self.manual_offset = manual_offset = 0.0
        self.band_fc = band_fc = 145.8
        self.auto_pass = auto_pass = 1
        self.audio_rate = audio_rate = 48000
        self.audio_freq = audio_freq = 1000

        ##################################################
        # Blocks
        ##################################################

        self._volume_range = qtgui.Range(0.0, 1.0, 0.05, 0.25, 150)
        self._volume_win = qtgui.RangeWidget(self._volume_range, self.set_volume, "Volume Audio", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._volume_win, 2, 2, 1, 1)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        # Create the options list
        self._tracking_enable_options = [1, 0]
        # Create the labels list
        self._tracking_enable_labels = ['AUTO-TRACK ON', 'OFF / Manual Tuning']
        # Create the combo box
        # Create the radio buttons
        self._tracking_enable_group_box = Qt.QGroupBox("Kompensasi Doppler RX" + ": ")
        self._tracking_enable_box = Qt.QHBoxLayout()
        class variable_chooser_button_group(Qt.QButtonGroup):
            def __init__(self, parent=None):
                Qt.QButtonGroup.__init__(self, parent)
            @pyqtSlot(int)
            def updateButtonChecked(self, button_id):
                self.button(button_id).setChecked(True)
        self._tracking_enable_button_group = variable_chooser_button_group()
        self._tracking_enable_group_box.setLayout(self._tracking_enable_box)
        for i, _label in enumerate(self._tracking_enable_labels):
            radio_button = Qt.QRadioButton(_label)
            self._tracking_enable_box.addWidget(radio_button)
            self._tracking_enable_button_group.addButton(radio_button, i)
        self._tracking_enable_callback = lambda i: Qt.QMetaObject.invokeMethod(self._tracking_enable_button_group, "updateButtonChecked", Qt.Q_ARG("int", self._tracking_enable_options.index(i)))
        self._tracking_enable_callback(self.tracking_enable)
        self._tracking_enable_button_group.buttonClicked[int].connect(
            lambda i: self.set_tracking_enable(self._tracking_enable_options[i]))
        self.top_grid_layout.addWidget(self._tracking_enable_group_box, 3, 0, 1, 1)
        for r in range(3, 4):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.tabs = Qt.QTabWidget()
        self.tabs_widget_0 = Qt.QWidget()
        self.tabs_layout_0 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_0)
        self.tabs_grid_layout_0 = Qt.QGridLayout()
        self.tabs_layout_0.addLayout(self.tabs_grid_layout_0)
        self.tabs.addTab(self.tabs_widget_0, 'Spektrum & Waterfall (Pre vs Post Tracking)')
        self.tabs_widget_1 = Qt.QWidget()
        self.tabs_layout_1 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_1)
        self.tabs_grid_layout_1 = Qt.QGridLayout()
        self.tabs_layout_1.addLayout(self.tabs_grid_layout_1)
        self.tabs.addTab(self.tabs_widget_1, 'Konstelasi Telemetri BPSK/QPSK')
        self.tabs_widget_2 = Qt.QWidget()
        self.tabs_layout_2 = Qt.QBoxLayout(Qt.QBoxLayout.TopToBottom, self.tabs_widget_2)
        self.tabs_grid_layout_2 = Qt.QGridLayout()
        self.tabs_layout_2.addLayout(self.tabs_grid_layout_2)
        self.tabs.addTab(self.tabs_widget_2, 'Audio WBFM & Metrik Orbit')
        self.top_grid_layout.addWidget(self.tabs, 4, 0, 1, 3)
        for r in range(4, 5):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._rain_db_range = qtgui.Range(0.0, 12.0, 0.5, 0.0, 150)
        self._rain_db_win = qtgui.RangeWidget(self._rain_db_range, self.set_rain_db, "Redaman Hujan Zenith (dB)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._rain_db_win, 1, 2, 1, 1)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._pass_pos_range = qtgui.Range(-1.1, 1.1, 0.02, 0.0, 200)
        self._pass_pos_win = qtgui.RangeWidget(self._pass_pos_range, self.set_pass_pos, "Posisi Lintasan Manual (-1.1 AOS .. 0 Zenith .. +1.1 LOS)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._pass_pos_win, 1, 0, 1, 2)
        for r in range(1, 2):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._noise_amp_range = qtgui.Range(0.0, 0.4, 0.01, 0.05, 150)
        self._noise_amp_win = qtgui.RangeWidget(self._noise_amp_range, self.set_noise_amp, "Noise AWGN", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._noise_amp_win, 2, 0, 1, 1)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 1):
            self.top_grid_layout.setColumnStretch(c, 1)
        # Create the options list
        self._mod_scheme_options = [[(-1+0j), (1+0j), (-1+0j), (1+0j)], [(-0.7071-0.7071j), (-0.7071+0.7071j), (0.7071-0.7071j), (0.7071+0.7071j)]]
        # Create the labels list
        self._mod_scheme_labels = ['BPSK', 'QPSK']
        # Create the combo box
        # Create the radio buttons
        self._mod_scheme_group_box = Qt.QGroupBox("Modulasi Telemetri" + ": ")
        self._mod_scheme_box = Qt.QHBoxLayout()
        class variable_chooser_button_group(Qt.QButtonGroup):
            def __init__(self, parent=None):
                Qt.QButtonGroup.__init__(self, parent)
            @pyqtSlot(int)
            def updateButtonChecked(self, button_id):
                self.button(button_id).setChecked(True)
        self._mod_scheme_button_group = variable_chooser_button_group()
        self._mod_scheme_group_box.setLayout(self._mod_scheme_box)
        for i, _label in enumerate(self._mod_scheme_labels):
            radio_button = Qt.QRadioButton(_label)
            self._mod_scheme_box.addWidget(radio_button)
            self._mod_scheme_button_group.addButton(radio_button, i)
        self._mod_scheme_callback = lambda i: Qt.QMetaObject.invokeMethod(self._mod_scheme_button_group, "updateButtonChecked", Qt.Q_ARG("int", self._mod_scheme_options.index(i)))
        self._mod_scheme_callback(self.mod_scheme)
        self._mod_scheme_button_group.buttonClicked[int].connect(
            lambda i: self.set_mod_scheme(self._mod_scheme_options[i]))
        self.top_grid_layout.addWidget(self._mod_scheme_group_box, 3, 2, 1, 1)
        for r in range(3, 4):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._manual_offset_range = qtgui.Range(-60000, 60000, 100, 0.0, 150)
        self._manual_offset_win = qtgui.RangeWidget(self._manual_offset_range, self.set_manual_offset, "Manual Doppler Tuning (Hz)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._manual_offset_win, 3, 1, 1, 1)
        for r in range(3, 4):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        # Create the options list
        self._band_fc_options = [145.8, 437.0, 2200.0]
        # Create the labels list
        self._band_fc_labels = ['VHF 145.8 MHz (ISS/CubeSat)', 'UHF 437.0 MHz (CubeSat)', 'S-Band 2.2 GHz (Telemetry)']
        # Create the combo box
        # Create the radio buttons
        self._band_fc_group_box = Qt.QGroupBox("Pita Frekuensi Satelit" + ": ")
        self._band_fc_box = Qt.QHBoxLayout()
        class variable_chooser_button_group(Qt.QButtonGroup):
            def __init__(self, parent=None):
                Qt.QButtonGroup.__init__(self, parent)
            @pyqtSlot(int)
            def updateButtonChecked(self, button_id):
                self.button(button_id).setChecked(True)
        self._band_fc_button_group = variable_chooser_button_group()
        self._band_fc_group_box.setLayout(self._band_fc_box)
        for i, _label in enumerate(self._band_fc_labels):
            radio_button = Qt.QRadioButton(_label)
            self._band_fc_box.addWidget(radio_button)
            self._band_fc_button_group.addButton(radio_button, i)
        self._band_fc_callback = lambda i: Qt.QMetaObject.invokeMethod(self._band_fc_button_group, "updateButtonChecked", Qt.Q_ARG("int", self._band_fc_options.index(i)))
        self._band_fc_callback(self.band_fc)
        self._band_fc_button_group.buttonClicked[int].connect(
            lambda i: self.set_band_fc(self._band_fc_options[i]))
        self.top_grid_layout.addWidget(self._band_fc_group_box, 0, 0, 1, 2)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(0, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        # Create the options list
        self._auto_pass_options = [1, 0]
        # Create the labels list
        self._auto_pass_labels = ['Auto-Pass (30s)', 'Manual Slider']
        # Create the combo box
        # Create the radio buttons
        self._auto_pass_group_box = Qt.QGroupBox("Mode Lintasan" + ": ")
        self._auto_pass_box = Qt.QHBoxLayout()
        class variable_chooser_button_group(Qt.QButtonGroup):
            def __init__(self, parent=None):
                Qt.QButtonGroup.__init__(self, parent)
            @pyqtSlot(int)
            def updateButtonChecked(self, button_id):
                self.button(button_id).setChecked(True)
        self._auto_pass_button_group = variable_chooser_button_group()
        self._auto_pass_group_box.setLayout(self._auto_pass_box)
        for i, _label in enumerate(self._auto_pass_labels):
            radio_button = Qt.QRadioButton(_label)
            self._auto_pass_box.addWidget(radio_button)
            self._auto_pass_button_group.addButton(radio_button, i)
        self._auto_pass_callback = lambda i: Qt.QMetaObject.invokeMethod(self._auto_pass_button_group, "updateButtonChecked", Qt.Q_ARG("int", self._auto_pass_options.index(i)))
        self._auto_pass_callback(self.auto_pass)
        self._auto_pass_button_group.buttonClicked[int].connect(
            lambda i: self.set_auto_pass(self._auto_pass_options[i]))
        self.top_grid_layout.addWidget(self._auto_pass_group_box, 0, 2, 1, 1)
        for r in range(0, 1):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(2, 3):
            self.top_grid_layout.setColumnStretch(c, 1)
        self._audio_freq_range = qtgui.Range(300, 3000, 50, 1000, 150)
        self._audio_freq_win = qtgui.RangeWidget(self._audio_freq_range, self.set_audio_freq, "Frekuensi Audio (Hz)", "counter_slider", float, QtCore.Qt.Horizontal)
        self.top_grid_layout.addWidget(self._audio_freq_win, 2, 1, 1, 1)
        for r in range(2, 3):
            self.top_grid_layout.setRowStretch(r, 1)
        for c in range(1, 2):
            self.top_grid_layout.setColumnStretch(c, 1)
        self.qtgui_waterfall_sink_x_0 = qtgui.waterfall_sink_c(
            1024, #size
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            samp_rate, #bw
            "Waterfall Pre-Tracking (Kurva-S Doppler Asli)", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_waterfall_sink_x_0.set_update_time(0.10)
        self.qtgui_waterfall_sink_x_0.enable_grid(False)
        self.qtgui_waterfall_sink_x_0.enable_axis_labels(True)



        labels = ["RF Spectrum", "", "", "", "",
                  "", "", "", "", ""]
        colors = [0, 1, 2, 3, 5,
                  6, 0, 1, 2, 3]
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
                  1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_waterfall_sink_x_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_waterfall_sink_x_0.set_line_label(i, labels[i])
            self.qtgui_waterfall_sink_x_0.set_color_map(i, colors[i])
            self.qtgui_waterfall_sink_x_0.set_line_alpha(i, alphas[i])

        self.qtgui_waterfall_sink_x_0.set_intensity_range(-120, 10)

        self._qtgui_waterfall_sink_x_0_win = sip.wrapinstance(self.qtgui_waterfall_sink_x_0.qwidget(), Qt.QWidget)

        self.tabs_grid_layout_0.addWidget(self._qtgui_waterfall_sink_x_0_win, 0, 0, 1, 1)
        for r in range(0, 1):
            self.tabs_grid_layout_0.setRowStretch(r, 1)
        for c in range(0, 1):
            self.tabs_grid_layout_0.setColumnStretch(c, 1)
        self.qtgui_time_sink_x_0 = qtgui.time_sink_f(
            1024, #size
            audio_rate, #samp_rate
            "Audio WBFM Demodulasi", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_time_sink_x_0.set_update_time(0.10)
        self.qtgui_time_sink_x_0.set_y_axis(-1.2, 1.2)

        self.qtgui_time_sink_x_0.set_y_label('Amplitude', "V")

        self.qtgui_time_sink_x_0.enable_tags(True)
        self.qtgui_time_sink_x_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, 0, "")
        self.qtgui_time_sink_x_0.enable_autoscale(False)
        self.qtgui_time_sink_x_0.enable_grid(True)
        self.qtgui_time_sink_x_0.enable_axis_labels(True)
        self.qtgui_time_sink_x_0.enable_control_panel(False)
        self.qtgui_time_sink_x_0.enable_stem_plot(False)


        labels = ["Audio WBFM", "Signal 2", "Signal 3", "Signal 4", "Signal 5",
            "Signal 6", "Signal 7", "Signal 8", "Signal 9", "Signal 10"]
        widths = [2, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ['blue', 'red', 'green', 'black', 'cyan',
            'magenta', 'yellow', 'dark red', 'dark green', 'dark blue']
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]
        styles = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        markers = [-1, -1, -1, -1, -1,
            -1, -1, -1, -1, -1]


        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_time_sink_x_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_time_sink_x_0.set_line_label(i, labels[i])
            self.qtgui_time_sink_x_0.set_line_width(i, widths[i])
            self.qtgui_time_sink_x_0.set_line_color(i, colors[i])
            self.qtgui_time_sink_x_0.set_line_style(i, styles[i])
            self.qtgui_time_sink_x_0.set_line_marker(i, markers[i])
            self.qtgui_time_sink_x_0.set_line_alpha(i, alphas[i])

        self._qtgui_time_sink_x_0_win = sip.wrapinstance(self.qtgui_time_sink_x_0.qwidget(), Qt.QWidget)
        self.tabs_grid_layout_2.addWidget(self._qtgui_time_sink_x_0_win, 0, 0, 1, 2)
        for r in range(0, 1):
            self.tabs_grid_layout_2.setRowStretch(r, 1)
        for c in range(0, 2):
            self.tabs_grid_layout_2.setColumnStretch(c, 1)
        self.qtgui_number_sink_el = qtgui.number_sink(
            gr.sizeof_float,
            0,
            qtgui.NUM_GRAPH_HORIZ,
            1,
            None # parent
        )
        self.qtgui_number_sink_el.set_update_time(0.10)
        self.qtgui_number_sink_el.set_title("Sudut Elevasi")

        labels = ['Elevasi', '', '', '', '',
            '', '', '', '', '']
        units = ['deg', '', '', '', '',
            '', '', '', '', '']
        colors = [("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"),
            ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black")]
        factor = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]

        for i in range(1):
            self.qtgui_number_sink_el.set_min(i, -15)
            self.qtgui_number_sink_el.set_max(i, 90)
            self.qtgui_number_sink_el.set_color(i, colors[i][0], colors[i][1])
            if len(labels[i]) == 0:
                self.qtgui_number_sink_el.set_label(i, "Data {0}".format(i))
            else:
                self.qtgui_number_sink_el.set_label(i, labels[i])
            self.qtgui_number_sink_el.set_unit(i, units[i])
            self.qtgui_number_sink_el.set_factor(i, factor[i])

        self.qtgui_number_sink_el.enable_autoscale(False)
        self._qtgui_number_sink_el_win = sip.wrapinstance(self.qtgui_number_sink_el.qwidget(), Qt.QWidget)
        self.tabs_grid_layout_2.addWidget(self._qtgui_number_sink_el_win, 1, 1, 1, 1)
        for r in range(1, 2):
            self.tabs_grid_layout_2.setRowStretch(r, 1)
        for c in range(1, 2):
            self.tabs_grid_layout_2.setColumnStretch(c, 1)
        self.qtgui_number_sink_dop = qtgui.number_sink(
            gr.sizeof_float,
            0,
            qtgui.NUM_GRAPH_HORIZ,
            1,
            None # parent
        )
        self.qtgui_number_sink_dop.set_update_time(0.10)
        self.qtgui_number_sink_dop.set_title("Doppler Shift")

        labels = ['Doppler', '', '', '', '',
            '', '', '', '', '']
        units = ['Hz', '', '', '', '',
            '', '', '', '', '']
        colors = [("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"),
            ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black"), ("black", "black")]
        factor = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]

        for i in range(1):
            self.qtgui_number_sink_dop.set_min(i, -60000)
            self.qtgui_number_sink_dop.set_max(i, 60000)
            self.qtgui_number_sink_dop.set_color(i, colors[i][0], colors[i][1])
            if len(labels[i]) == 0:
                self.qtgui_number_sink_dop.set_label(i, "Data {0}".format(i))
            else:
                self.qtgui_number_sink_dop.set_label(i, labels[i])
            self.qtgui_number_sink_dop.set_unit(i, units[i])
            self.qtgui_number_sink_dop.set_factor(i, factor[i])

        self.qtgui_number_sink_dop.enable_autoscale(False)
        self._qtgui_number_sink_dop_win = sip.wrapinstance(self.qtgui_number_sink_dop.qwidget(), Qt.QWidget)
        self.tabs_grid_layout_2.addWidget(self._qtgui_number_sink_dop_win, 1, 0, 1, 1)
        for r in range(1, 2):
            self.tabs_grid_layout_2.setRowStretch(r, 1)
        for c in range(0, 1):
            self.tabs_grid_layout_2.setColumnStretch(c, 1)
        self.qtgui_freq_sink_x_0 = qtgui.freq_sink_c(
            1024, #size
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            samp_rate, #bw
            "Spektrum Pre-Tracking vs Post-Tracking", #name
            2,
            None # parent
        )
        self.qtgui_freq_sink_x_0.set_update_time(0.10)
        self.qtgui_freq_sink_x_0.set_y_axis((-120), 10)
        self.qtgui_freq_sink_x_0.set_y_label('Relative Gain', 'dB')
        self.qtgui_freq_sink_x_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, 0.0, 0, "")
        self.qtgui_freq_sink_x_0.enable_autoscale(False)
        self.qtgui_freq_sink_x_0.enable_grid(True)
        self.qtgui_freq_sink_x_0.set_fft_average(0.2)
        self.qtgui_freq_sink_x_0.enable_axis_labels(True)
        self.qtgui_freq_sink_x_0.enable_control_panel(False)
        self.qtgui_freq_sink_x_0.set_fft_window_normalized(False)



        labels = ["Pre-Tracking (Raw RX)", "Post-Tracking (Locked)", "Signal 3", "Signal 4", "Signal 5",
            "Signal 6", "Signal 7", "Signal 8", "Signal 9", "Signal 10"]
        widths = [2, 2, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "green", "black", "cyan",
            "magenta", "yellow", "dark red", "dark green", "dark blue"]
        alphas = [1.0, 1.0, 1.0, 1.0, 1.0,
            1.0, 1.0, 1.0, 1.0, 1.0]

        for i in range(2):
            if len(labels[i]) == 0:
                self.qtgui_freq_sink_x_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_freq_sink_x_0.set_line_label(i, labels[i])
            self.qtgui_freq_sink_x_0.set_line_width(i, widths[i])
            self.qtgui_freq_sink_x_0.set_line_color(i, colors[i])
            self.qtgui_freq_sink_x_0.set_line_alpha(i, alphas[i])

        self._qtgui_freq_sink_x_0_win = sip.wrapinstance(self.qtgui_freq_sink_x_0.qwidget(), Qt.QWidget)
        self.tabs_grid_layout_0.addWidget(self._qtgui_freq_sink_x_0_win, 1, 0, 1, 1)
        for r in range(1, 2):
            self.tabs_grid_layout_0.setRowStretch(r, 1)
        for c in range(0, 1):
            self.tabs_grid_layout_0.setColumnStretch(c, 1)
        self.qtgui_const_sink_x_0 = qtgui.const_sink_c(
            1024, #size
            "Konstelasi Telemetri BPSK / QPSK", #name
            1, #number of inputs
            None # parent
        )
        self.qtgui_const_sink_x_0.set_update_time(0.10)
        self.qtgui_const_sink_x_0.set_y_axis((-2), 2)
        self.qtgui_const_sink_x_0.set_x_axis((-2), 2)
        self.qtgui_const_sink_x_0.set_trigger_mode(qtgui.TRIG_MODE_FREE, qtgui.TRIG_SLOPE_POS, 0.0, 0, "")
        self.qtgui_const_sink_x_0.enable_autoscale(False)
        self.qtgui_const_sink_x_0.enable_grid(True)
        self.qtgui_const_sink_x_0.enable_axis_labels(True)


        labels = ["Simbol BPSK/QPSK", "Signal 2", "Signal 3", "Signal 4", "Signal 5",
            "Signal 6", "Signal 7", "Signal 8", "Signal 9", "Signal 10"]
        widths = [1, 1, 1, 1, 1,
            1, 1, 1, 1, 1]
        colors = ["blue", "red", "green", "black", "cyan",
            "magenta", "yellow", "dark red", "dark green", "dark blue"]
        styles = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        markers = [0, 0, 0, 0, 0,
            0, 0, 0, 0, 0]
        alphas = [0.85, 0.85, 0.85, 0.85, 0.85,
            0.85, 0.85, 0.85, 0.85, 0.85]

        for i in range(1):
            if len(labels[i]) == 0:
                self.qtgui_const_sink_x_0.set_line_label(i, "Data {0}".format(i))
            else:
                self.qtgui_const_sink_x_0.set_line_label(i, labels[i])
            self.qtgui_const_sink_x_0.set_line_width(i, widths[i])
            self.qtgui_const_sink_x_0.set_line_color(i, colors[i])
            self.qtgui_const_sink_x_0.set_line_style(i, styles[i])
            self.qtgui_const_sink_x_0.set_line_marker(i, markers[i])
            self.qtgui_const_sink_x_0.set_line_alpha(i, alphas[i])

        self._qtgui_const_sink_x_0_win = sip.wrapinstance(self.qtgui_const_sink_x_0.qwidget(), Qt.QWidget)
        self.tabs_grid_layout_1.addWidget(self._qtgui_const_sink_x_0_win, 0, 0, 1, 1)
        for r in range(0, 1):
            self.tabs_grid_layout_1.setRowStretch(r, 1)
        for c in range(0, 1):
            self.tabs_grid_layout_1.setColumnStretch(c, 1)
        self.low_pass_filter_fm = filter.fir_filter_ccf(
            1,
            firdes.low_pass(
                1,
                samp_rate,
                25000,
                5000,
                window.WIN_HAMMING,
                6.76))
        self.low_pass_filter_dig = filter.fir_filter_ccf(
            10,
            firdes.low_pass(
                1,
                samp_rate,
                8000,
                2000,
                window.WIN_HAMMING,
                6.76))
        self.epy_sat_dashboard_0 = epy_sat_dashboard_0.blk(fc_mhz=band_fc, orbit_km=550.0, rain_db=rain_db, noise_amp=noise_amp)
        self.epy_leo_channel_0 = epy_leo_channel_0.blk(samp_rate=samp_rate, fc_mhz=band_fc, orbit_km=550.0, auto_pass=auto_pass, pass_pos=pass_pos, pass_duration=30.0, rain_db=rain_db)
        self.epy_doppler_comp_0 = epy_doppler_comp_0.blk(samp_rate=samp_rate, tracking_enable=tracking_enable, manual_offset_hz=manual_offset)
        self.digital_chunks_to_symbols_xx_0 = digital.chunks_to_symbols_ic(mod_scheme, 1)
        self.blocks_throttle_0 = blocks.throttle(gr.sizeof_gr_complex*1, samp_rate,True)
        self.blocks_rms_xx_0 = blocks.rms_cf(0.001)
        self.blocks_repeat_0 = blocks.repeat(gr.sizeof_gr_complex*1, 60)
        self.blocks_multiply_xx_up = blocks.multiply_vcc(1)
        self.blocks_multiply_xx_dn = blocks.multiply_vcc(1)
        self.blocks_multiply_const_vxx_0 = blocks.multiply_const_ff(volume)
        self.blocks_add_xx_tx = blocks.add_vcc(1)
        self.blocks_add_xx_ch = blocks.add_vcc(1)
        self.audio_sink_0 = audio.sink(audio_rate, '', True)
        self.analog_wfm_tx_0 = analog.wfm_tx(
        	audio_rate=audio_rate,
        	quad_rate=samp_rate,
        	tau=(75e-6),
        	max_dev=15e3,
        	fh=(-1.0),
        )
        self.analog_wfm_rcv_0 = analog.wfm_rcv(
        	quad_rate=samp_rate,
        	audio_decimation=5,
        )
        self.analog_sig_source_x_up = analog.sig_source_c(samp_rate, analog.GR_COS_WAVE, 60000, 0.45, 0, 0)
        self.analog_sig_source_x_dn = analog.sig_source_c(samp_rate, analog.GR_COS_WAVE, (-60000), 2.2, 0, 0)
        self.analog_sig_source_x_0 = analog.sig_source_f(audio_rate, analog.GR_COS_WAVE, audio_freq, 0.8, 0, 0)
        self.analog_random_source_x_0 = blocks.vector_source_i(list(map(int, numpy.random.randint(0, 4, 4096))), True)
        self.analog_fastnoise_source_x_0 = analog.fastnoise_source_c(analog.GR_GAUSSIAN, noise_amp, 0, 8192)


        ##################################################
        # Connections
        ##################################################
        self.connect((self.analog_fastnoise_source_x_0, 0), (self.blocks_add_xx_ch, 1))
        self.connect((self.analog_random_source_x_0, 0), (self.digital_chunks_to_symbols_xx_0, 0))
        self.connect((self.analog_sig_source_x_0, 0), (self.analog_wfm_tx_0, 0))
        self.connect((self.analog_sig_source_x_dn, 0), (self.blocks_multiply_xx_dn, 1))
        self.connect((self.analog_sig_source_x_up, 0), (self.blocks_multiply_xx_up, 1))
        self.connect((self.analog_wfm_rcv_0, 0), (self.blocks_multiply_const_vxx_0, 0))
        self.connect((self.analog_wfm_tx_0, 0), (self.blocks_add_xx_tx, 0))
        self.connect((self.blocks_add_xx_ch, 0), (self.epy_doppler_comp_0, 0))
        self.connect((self.blocks_add_xx_ch, 0), (self.qtgui_freq_sink_x_0, 0))
        self.connect((self.blocks_add_xx_ch, 0), (self.qtgui_waterfall_sink_x_0, 0))
        self.connect((self.blocks_add_xx_tx, 0), (self.blocks_throttle_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.audio_sink_0, 0))
        self.connect((self.blocks_multiply_const_vxx_0, 0), (self.qtgui_time_sink_x_0, 0))
        self.connect((self.blocks_multiply_xx_dn, 0), (self.low_pass_filter_dig, 0))
        self.connect((self.blocks_multiply_xx_up, 0), (self.blocks_add_xx_tx, 1))
        self.connect((self.blocks_repeat_0, 0), (self.blocks_multiply_xx_up, 0))
        self.connect((self.blocks_rms_xx_0, 0), (self.epy_sat_dashboard_0, 0))
        self.connect((self.blocks_throttle_0, 0), (self.epy_leo_channel_0, 0))
        self.connect((self.digital_chunks_to_symbols_xx_0, 0), (self.blocks_repeat_0, 0))
        self.connect((self.epy_doppler_comp_0, 0), (self.blocks_multiply_xx_dn, 0))
        self.connect((self.epy_doppler_comp_0, 0), (self.low_pass_filter_fm, 0))
        self.connect((self.epy_doppler_comp_0, 0), (self.qtgui_freq_sink_x_0, 1))
        self.connect((self.epy_leo_channel_0, 0), (self.blocks_add_xx_ch, 0))
        self.connect((self.epy_leo_channel_0, 1), (self.epy_doppler_comp_0, 1))
        self.connect((self.epy_leo_channel_0, 1), (self.epy_sat_dashboard_0, 1))
        self.connect((self.epy_leo_channel_0, 2), (self.epy_sat_dashboard_0, 2))
        self.connect((self.epy_leo_channel_0, 1), (self.qtgui_number_sink_dop, 0))
        self.connect((self.epy_leo_channel_0, 2), (self.qtgui_number_sink_el, 0))
        self.connect((self.low_pass_filter_dig, 0), (self.qtgui_const_sink_x_0, 0))
        self.connect((self.low_pass_filter_fm, 0), (self.analog_wfm_rcv_0, 0))
        self.connect((self.low_pass_filter_fm, 0), (self.blocks_rms_xx_0, 0))


    def closeEvent(self, event):
        self.settings = Qt.QSettings("gnuradio/flowgraphs", "percobaan2_leo_doppler_telemetry")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_volume(self):
        return self.volume

    def set_volume(self, volume):
        self.volume = volume
        self.blocks_multiply_const_vxx_0.set_k(self.volume)

    def get_tracking_enable(self):
        return self.tracking_enable

    def set_tracking_enable(self, tracking_enable):
        self.tracking_enable = tracking_enable
        self._tracking_enable_callback(self.tracking_enable)
        self.epy_doppler_comp_0.tracking_enable = self.tracking_enable

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.analog_sig_source_x_up.set_sampling_freq(self.samp_rate)
        self.blocks_throttle_0.set_sample_rate(self.samp_rate)
        self.epy_leo_channel_0.samp_rate = self.samp_rate
        self.qtgui_waterfall_sink_x_0.set_frequency_range(0, self.samp_rate)
        self.epy_doppler_comp_0.samp_rate = self.samp_rate
        self.qtgui_freq_sink_x_0.set_frequency_range(0, self.samp_rate)
        self.low_pass_filter_fm.set_taps(firdes.low_pass(1, self.samp_rate, 25000, 5000, window.WIN_HAMMING, 6.76))
        self.analog_sig_source_x_dn.set_sampling_freq(self.samp_rate)
        self.low_pass_filter_dig.set_taps(firdes.low_pass(1, self.samp_rate, 8000, 2000, window.WIN_HAMMING, 6.76))

    def get_rain_db(self):
        return self.rain_db

    def set_rain_db(self, rain_db):
        self.rain_db = rain_db
        self.epy_leo_channel_0.rain_db = self.rain_db
        self.epy_sat_dashboard_0.rain_db = self.rain_db

    def get_pass_pos(self):
        return self.pass_pos

    def set_pass_pos(self, pass_pos):
        self.pass_pos = pass_pos
        self.epy_leo_channel_0.pass_pos = self.pass_pos

    def get_noise_amp(self):
        return self.noise_amp

    def set_noise_amp(self, noise_amp):
        self.noise_amp = noise_amp
        self.analog_fastnoise_source_x_0.set_amplitude(self.noise_amp)
        self.epy_sat_dashboard_0.noise_amp = self.noise_amp

    def get_mod_scheme(self):
        return self.mod_scheme

    def set_mod_scheme(self, mod_scheme):
        self.mod_scheme = mod_scheme
        self._mod_scheme_callback(self.mod_scheme)
        self.digital_chunks_to_symbols_xx_0.set_symbol_table(self.mod_scheme)

    def get_manual_offset(self):
        return self.manual_offset

    def set_manual_offset(self, manual_offset):
        self.manual_offset = manual_offset
        self.epy_doppler_comp_0.manual_offset_hz = self.manual_offset

    def get_band_fc(self):
        return self.band_fc

    def set_band_fc(self, band_fc):
        self.band_fc = band_fc
        self._band_fc_callback(self.band_fc)
        self.epy_leo_channel_0.fc_mhz = self.band_fc
        self.epy_sat_dashboard_0.fc_mhz = self.band_fc

    def get_auto_pass(self):
        return self.auto_pass

    def set_auto_pass(self, auto_pass):
        self.auto_pass = auto_pass
        self._auto_pass_callback(self.auto_pass)
        self.epy_leo_channel_0.auto_pass = self.auto_pass

    def get_audio_rate(self):
        return self.audio_rate

    def set_audio_rate(self, audio_rate):
        self.audio_rate = audio_rate
        self.analog_sig_source_x_0.set_sampling_freq(self.audio_rate)
        self.qtgui_time_sink_x_0.set_samp_rate(self.audio_rate)

    def get_audio_freq(self):
        return self.audio_freq

    def set_audio_freq(self, audio_freq):
        self.audio_freq = audio_freq
        self.analog_sig_source_x_0.set_frequency(self.audio_freq)




def main(top_block_cls=percobaan2_leo_doppler_telemetry, options=None):

    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls()

    tb.start()
    tb.flowgraph_started.set()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()
