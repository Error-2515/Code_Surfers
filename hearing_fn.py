#!/usr/bin/env python3
"""
hearing_aid.py
Functional version of live hearing-aid prototype with Noise Gate
"""

import time
import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt, sosfilt_zi


# ------------------ Helper functions ------------------

def design_bandpass(lowcut, highcut, fs, order=4):
    """Return SOS coefficients for a bandpass filter."""
    ny = 0.5 * fs
    low = max(lowcut / ny, 1e-6)
    high = min(highcut / ny, 0.999999)
    sos = butter(order, [low, high], btype='band', output='sos')
    return sos


def rms(x):
    """Root mean square of a signal."""
    return np.sqrt(np.mean(x**2) + 1e-12)


prev_mag = None  # outside callback

def spectral_subtract(frame, noise_mag, alpha=0.4, smoothing=0.6):
    N = len(frame)
    window = np.hanning(N)
    spec = np.fft.rfft(frame * window)
    mag = np.abs(spec)
    phase = np.angle(spec)

    # Keep running average of magnitudes to smooth transitions
    global prev_mag
    if prev_mag is None:
        prev_mag = mag
    mag = smoothing * prev_mag + (1 - smoothing) * mag
    prev_mag = mag

    if noise_mag is None:
        clean_mag = mag
    else:
        if len(noise_mag) != len(mag):
            noise_mag = np.interp(
                np.linspace(0, 1, len(mag)),
                np.linspace(0, 1, len(noise_mag)),
                noise_mag
            )
        scaled_noise = noise_mag * (np.mean(mag) / (np.mean(noise_mag) + 1e-12))
        clean_mag = np.maximum(mag - alpha * scaled_noise, 0.2 * mag)  # safer floor

    new_spec = clean_mag * np.exp(1j * phase)
    out = np.fft.irfft(new_spec, n=N)
    out = out / (window.mean() + 1e-6)
    return out



def noise_gate(frame, threshold=0.005, reduction=0.5):
    """Attenuate (not mute) quiet parts of the signal."""
    level = rms(frame)
    if level < threshold:
        return frame * reduction
    return frame



def apply_agc(frame, gain, target_rms=0.08, attack=0.002, release=0.0002, max_gain=15.0):
    """Apply automatic gain control (AGC) with limiter."""
    current_rms = rms(frame)
    if current_rms < target_rms:
        desired_gain = target_rms / (current_rms + 1e-12)
        gain = (1 - attack) * gain + attack * min(desired_gain, max_gain)
    else:
        desired_gain = target_rms / (current_rms + 1e-12)
        gain = (1 - release) * gain + release * min(desired_gain, max_gain)

    applied = frame * gain
    applied = np.clip(applied, -0.95, 0.95)  # safety limiter
    return applied, gain


def calibrate_noise(fs=48000, channels=1, seconds=2.0):
    """Record ambient noise for noise profile calibration."""
    print(f"Calibrating noise for {seconds:.1f}s. Stay quiet...")
    frames = int(fs * seconds)
    recording = sd.rec(frames, samplerate=fs, channels=channels, dtype='float32')
    sd.wait()
    mono = recording.mean(axis=1) if channels > 1 else recording[:, 0]
    window = np.hanning(len(mono))
    spec = np.fft.rfft(mono * window)
    mag = np.abs(spec)
    print("Calibration done.")
    return mag


# ------------------ Streaming ------------------

def make_callback(sos, noise_mag=None, agc_enabled=True, ng_enabled=True, target_rms=0.02):
    gain = 1.0
    zi = np.zeros((sos.shape[0], 2))  # filter state

    def callback(indata, outdata, frames, time_info, status):
        nonlocal gain, zi
        if status:
            print("Stream status:", status)

        data = indata[:, 0]  # mono

        # Bandpass with stateful filtering
        filtered, zi = sosfilt(sos, data, zi=zi)

        # Noise gate first
# Spectral subtraction first
        if noise_mag is not None:
            filtered = spectral_subtract(filtered, noise_mag)

        # Then noise gate (gentle)
        if ng_enabled:
            filtered = noise_gate(filtered, threshold=0.01, reduction=0.3)

        # Then AGC
        if agc_enabled:
            processed, gain = apply_agc(filtered, gain, target_rms=target_rms)
        else:
            processed = filtered


        outdata[:] = processed.reshape(-1, 1).astype('float32')

    return callback


# in high_freq.py — replace start_stream(...) with this:
# in high_freq.py — replace start_stream(...) with this:

def start_stream(fs=48000, blocksize=2048, channels=1,
                 low=100.0, high=8000.0,
                 calibrate=False, agc=True, noise_gate_enabled=True,
                 stop_event=None):
    """Start live hearing-aid audio stream. stop_event: threading.Event to stop cleanly."""
    sos = design_bandpass(low, high, fs)

    noise_mag = None
    if calibrate:
        noise_mag = calibrate_noise(fs, channels)

    cb = make_callback(sos,
                       noise_mag=noise_mag,
                       agc_enabled=agc,
                       ng_enabled=noise_gate_enabled,
                       target_rms=0.05)

    print("Starting stream... Press Stop from UI to stop.")
    with sd.Stream(samplerate=fs,
                   blocksize=blocksize,
                   channels=channels,
                   dtype='float32',
                   callback=cb,
                   latency='low'):
        try:
            while True:
                if stop_event is not None and stop_event.is_set():
                    print("Stop event received — stopping stream.")
                    break
                time.sleep(0.1)
        except KeyboardInterrupt:
            print("\nStopped by KeyboardInterrupt.")



# ------------------ Test Code ------------------

if __name__ == "__main__":
    # Quick test run
    start_stream(
        fs=48000,
        blocksize=4096,
        channels=1,
        low=400,         # tighter voice band
        high=4000,
        calibrate=False,  # enable noise calibration
        agc=True,        # enable AGC
        noise_gate_enabled=True  # enable noise gate
    )
