## How it works

This project implements a **4-Tap Multiplierless Finite Impulse Response (FIR) Digital Coprocessor** designed for ultra-low-power **digital hearing aid** applications. 

Audio samples enter via `ui_in[7:0]` in 8-bit offset-binary format (centered at `128` for silence). Internally, the design subtracts the DC offset to operate in 9-bit signed two's complement arithmetic and shifts samples through a 4-stage synchronous delay line (`x0` to `x3`). To fit within a single Tiny Tapeout tile without dedicated hardware multipliers, all filter coefficients use power-of-two shift-and-add operations:

* **Mode `00` (Bypass):** $y[n] = x[n]$ — Direct pass-through for  baseline calibration.
* **Mode `01` (Low-Pass Smoothing):** $y[n] = (x[n] + 2x[n-1] + 2x[n-2] + x[n-3]) \gg 3$ — Attenuates high-frequency hiss and sibilance.
* **Mode `10` (Vocal Band-Pass):** $y[n] = (x[n] + x[n-1] - x[n-2] - x[n-3]) \gg 2$ — Rejects DC drift and low-frequency environmental rumble while preserving human speech frequencies.
* **Mode `11` (Protection Attenuator):** $y[n] = x[n] \gg 1$ — Applies a $-6\text{ dB}$ gain reduction for loud environments.

The processed output is re-centered (`+128`), clamped to `[0, 255]` to prevent wrap-around distortion, and registered at `uo_out[7:0]`.

## How to test

1. Apply a sampling clock to `clk` (e.g., `8 kHz` to `48 kHz`) and pulse `rst_n` low to clear the internal delay registers (`uo_out` will initialize cleanly to `128`).
2. Select the desired hearing profile using `uio_in[1:0]`:
   * `00`: Bypass
   * `01`: Low-Pass Filter
   * `10`: Vocal Band-Pass Filter
   * `11`: $-6\text{ dB}$ Attenuator
3. Feed 8-bit unsigned audio samples (centered at `128`) into `ui_in[7:0]` from a microcontroller DAC/ADC bridge or Tiny Tapeout Commander.
4. Read the filtered digital audio stream from `uo_out[7:0]` (or connect an external R-2R resistor ladder DAC to listen to the processed audio).

## External hardware

Optional: An external 8-bit R-2R resistor ladder DAC and small audio amplifier connected to `uo_out[7:0]` for real-time audio listening, plus a microcontroller feeding digitized microphone samples into `ui_in[7:0]`.
