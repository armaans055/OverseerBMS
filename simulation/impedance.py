"""OverseerBMS analytical RC impedance and an ideal digital lock-in.

All outputs are SIMULATED, not measurements. This passive-network example
does not model the unidirectional sink, noise, ADC errors, or settling.
Run from any directory; results go to analysis/impedance/ in this repository.
"""

from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


RS_OHM = 10.0
RCT_OHM = 100.0
CDL_F = 100e-6
FS_HZ = 10_000
RECORD_S = 4.0
CURRENT_PEAK_A = 0.005
TONES_HZ = np.array([1, 2, 5, 10, 20, 50, 100, 200, 500, 1000], dtype=float)


def impedance(frequency_hz, rs=RS_OHM, rct=RCT_OHM, c=CDL_F):
    """Rs in series with parallel Rct and C; passive sign convention."""
    return rs + rct / (1 + 2j * np.pi * np.asarray(frequency_hz) * rct * c)


def lock_in(signal, frequency_hz, sample_rate_hz):
    """Complex peak phasor, using a coherent rectangular record."""
    n = np.arange(len(signal))
    centered = signal - np.mean(signal)
    reference = np.exp(-2j * np.pi * frequency_hz * n / sample_rate_hz)
    return 2.0 / len(signal) * np.dot(centered, reference)


def main():
    output = Path(__file__).resolve().parents[1] / "analysis" / "impedance"
    output.mkdir(parents=True, exist_ok=True)
    fc = 1 / (2 * np.pi * RCT_OHM * CDL_F)
    # These independent circuit identities catch sign and topology mistakes.
    np.testing.assert_allclose(impedance(0), RS_OHM + RCT_OHM)
    np.testing.assert_allclose(impedance(fc), RS_OHM + RCT_OHM / 2 - 1j * RCT_OHM / 2)
    np.testing.assert_allclose(impedance(1e12), RS_OHM, atol=1e-7)

    t = np.arange(round(FS_HZ * RECORD_S)) / FS_HZ
    estimated = []
    for f in TONES_HZ:
        assert np.isclose(f * RECORD_S, round(f * RECORD_S)), "Noncoherent tone"
        angle = 2 * np.pi * f * t
        z = impedance(f)
        current = CURRENT_PEAK_A * np.sin(angle)
        # Re{Z}*sin + Im{Z}*cos gives the correct voltage phase for sine current.
        voltage = CURRENT_PEAK_A * (z.real * np.sin(angle) + z.imag * np.cos(angle))
        estimated.append(lock_in(voltage, f, FS_HZ) / lock_in(current, f, FS_HZ))

    estimated = np.asarray(estimated)
    reference = impedance(TONES_HZ)
    error = np.abs(estimated - reference) / np.abs(reference)
    np.testing.assert_allclose(estimated, reference, rtol=1e-9, atol=1e-9)
    np.savetxt(
        output / "simulated_impedance.csv",
        np.column_stack([TONES_HZ, reference.real, reference.imag,
                         estimated.real, estimated.imag, error]),
        delimiter=",", comments="",
        header="frequency_hz,reference_real_ohm,reference_imag_ohm,"
               "simulated_estimate_real_ohm,simulated_estimate_imag_ohm,relative_complex_error",
    )
    sweep_s = float(np.sum(4 / TONES_HZ))
    metadata = {
        "data_kind": "ideal_simulation_not_hardware_measurements",
        "rs_ohm": RS_OHM, "rct_ohm": RCT_OHM, "c_f": CDL_F,
        "sample_rate_hz": FS_HZ, "record_s": RECORD_S,
        "corner_frequency_hz": fc,
        "four_cycle_sweep_acquisition_s": sweep_s,
        "proposal_multisine_acquisition_s": RECORD_S,
        "acquisition_only_speedup": sweep_s / RECORD_S,
        "max_relative_complex_error": float(error.max()),
        "excluded": ["noise", "settling", "ADC/DAC errors", "analog front end", "current sink", "battery"],
        "numpy_version": np.__version__, "matplotlib_version": matplotlib.__version__,
    }
    (output / "simulation_metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titleweight": "bold"})
    fig, axs = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    fig.set_facecolor("#f7fafb")
    f_plot = np.logspace(-1, 4, 500)
    z_plot = impedance(f_plot)
    navy, teal = "#16374a", "#008b87"
    axs[0, 0].semilogx(f_plot, abs(z_plot), color=navy)
    axs[0, 0].scatter(TONES_HZ, abs(estimated), color=teal, s=22, zorder=3)
    axs[0, 0].set(title="Magnitude |Z|", xlabel="Frequency (Hz)", ylabel="Impedance (ohm)")
    axs[0, 1].semilogx(f_plot, np.angle(z_plot, deg=True), color=navy)
    axs[0, 1].scatter(TONES_HZ, np.angle(estimated, deg=True), color=teal, s=22, zorder=3)
    axs[0, 1].set(title="Phase: voltage relative to current", xlabel="Frequency (Hz)", ylabel="Phase (degrees)")
    axs[1, 0].plot(z_plot.real, -z_plot.imag, color=navy, label="Analytical model")
    axs[1, 0].scatter(estimated.real, -estimated.imag, color=teal, s=22, label="Ideal lock-in estimates")
    axs[1, 0].scatter([RS_OHM + RCT_OHM / 2], [RCT_OHM / 2], marker="x", color="#c16a2d")
    axs[1, 0].set(title=f"Nyquist plot | corner = {fc:.2f} Hz", xlabel="Re(Z) (ohm)", ylabel="-Im(Z) (ohm)")
    axs[1, 0].set_aspect("equal", adjustable="box")
    axs[1, 0].legend(fontsize=8)
    f_demo = 10.0
    short_t = t[t < 0.2]
    angle = 2 * np.pi * f_demo * short_t
    z_demo = impedance(f_demo)
    axs[1, 1].plot(short_t, np.sin(angle), color=navy, label="Current / current peak")
    axs[1, 1].plot(short_t, np.sin(angle + np.angle(z_demo)), color=teal, label="Voltage / voltage peak")
    axs[1, 1].set(title="At 10 Hz, voltage lags current", xlabel="Time (s)", ylabel="Normalized amplitude")
    axs[1, 1].legend(fontsize=8, loc="lower left")
    for ax in axs.flat:
        ax.grid(alpha=0.17)
    fig.suptitle("OverseerBMS | know the answer before building the instrument\n"
                 "SIMULATION ONLY: Rs = 10 ohm, Rct = 100 ohm, C = 100 uF", fontsize=14, color=navy)
    fig.savefig(output / "impedance.png", dpi=170)
    plt.close(fig)

    print("PASS: circuit identities and ideal coherent lock-in agree.")
    print(f"Corner frequency: {fc:.6f} Hz; Z at corner: {impedance(fc):.6f} ohm")
    print(f"Maximum relative complex error: {error.max():.3e}")
    print(f"Proposal acquisition timing: {sweep_s:.3f} s / {RECORD_S:.3f} s = {sweep_s / RECORD_S:.3f}x")
    print("This is acquisition-only arithmetic, not measured algorithm performance.")
    print(f"Results: {output}")


if __name__ == "__main__":
    main()

