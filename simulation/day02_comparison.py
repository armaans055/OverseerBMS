from pathlib import Path
import csv
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


RS_OHM = 10.0
RCT_OHM = 100.0
CDL_F = 100e-6
SAMPLE_RATE_HZ = 10_000
FREQUENCIES_HZ = np.array([1, 2, 5, 10, 20, 50, 100, 200, 500, 1000], dtype=float)
CYCLES_PER_TONE = 4
CURRENT_PEAK_A = 0.5e-3
VOLTAGE_NOISE_STD_V = 5e-6
CURRENT_NOISE_STD_A = 0.5e-6
RANDOM_SEED = 20261216


def impedance(frequency_hz):
    return RS_OHM + RCT_OHM / (1 + 2j * np.pi * frequency_hz * RCT_OHM * CDL_F)


def lock_in(signal, frequency_hz):
    sample_index = np.arange(len(signal))
    reference = np.exp(-2j * np.pi * frequency_hz * sample_index / SAMPLE_RATE_HZ)
    return 2 * np.mean((signal - np.mean(signal)) * reference)


def make_record(frequencies_hz, duration_s, rng):
    time_s = np.arange(round(SAMPLE_RATE_HZ * duration_s)) / SAMPLE_RATE_HZ
    current_clean_a = np.zeros_like(time_s)
    voltage_clean_v = np.zeros_like(time_s)

    for frequency_hz in frequencies_hz:
        angle = 2 * np.pi * frequency_hz * time_s
        z = impedance(frequency_hz)
        current_clean_a += CURRENT_PEAK_A * np.sin(angle)
        voltage_clean_v += CURRENT_PEAK_A * (z.real * np.sin(angle) + z.imag * np.cos(angle))

    # Noise is an explicit simulation assumption, not a hardware specification.
    current_noisy_a = current_clean_a + rng.normal(0, CURRENT_NOISE_STD_A, len(time_s))
    voltage_noisy_v = voltage_clean_v + rng.normal(0, VOLTAGE_NOISE_STD_V, len(time_s))
    return current_clean_a, voltage_clean_v, current_noisy_a, voltage_noisy_v


def analyze_record(method, frequencies_hz, duration_s, rng):
    current_clean, voltage_clean, current_noisy, voltage_noisy = make_record(frequencies_hz, duration_s, rng)
    peak_current_a = float(np.max(np.abs(current_clean)))
    rms_current_a = float(np.sqrt(np.mean(current_clean**2)))
    crest_factor = peak_current_a / rms_current_a
    rows = []

    for frequency_hz in frequencies_hz:
        if not np.isclose(frequency_hz * duration_s, round(frequency_hz * duration_s)):
            raise ValueError(f"{frequency_hz:g} Hz is not coherent in a {duration_s:g} s record")

        reference_z = impedance(frequency_hz)
        ideal_z = lock_in(voltage_clean, frequency_hz) / lock_in(current_clean, frequency_hz)
        np.testing.assert_allclose(ideal_z, reference_z, rtol=1e-9, atol=1e-9)

        # Estimate impedance from measured-current and voltage phasors.
        estimate_z = lock_in(voltage_noisy, frequency_hz) / lock_in(current_noisy, frequency_hz)
        phase_error_deg = np.angle(estimate_z / reference_z, deg=True)
        rows.append({
            "method": method,
            "frequency_hz": frequency_hz,
            "reference_real_ohm": reference_z.real,
            "reference_imag_ohm": reference_z.imag,
            "estimate_real_ohm": estimate_z.real,
            "estimate_imag_ohm": estimate_z.imag,
            "complex_error_pct": 100 * abs(estimate_z - reference_z) / abs(reference_z),
            "magnitude_error_pct": 100 * abs(abs(estimate_z) - abs(reference_z)) / abs(reference_z),
            "phase_error_deg": phase_error_deg,
            "acquisition_s": duration_s,
            "per_tone_current_peak_a": CURRENT_PEAK_A,
            "total_current_peak_a": peak_current_a,
            "total_current_rms_a": rms_current_a,
            "crest_factor": crest_factor,
        })

    return rows


def main():
    output = Path(__file__).resolve().parents[1] / "analysis" / "day02"
    output.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(RANDOM_SEED)
    stepped_rows = []

    for frequency_hz in FREQUENCIES_HZ:
        duration_s = CYCLES_PER_TONE / frequency_hz
        stepped_rows.extend(analyze_record("stepped_sine", [frequency_hz], duration_s, rng))

    multisine_duration_s = CYCLES_PER_TONE / FREQUENCIES_HZ.min()
    multisine_rows = analyze_record("equal_phase_multisine", FREQUENCIES_HZ, multisine_duration_s, rng)
    rows = stepped_rows + multisine_rows

    with (output / "comparison.csv").open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    stepped_time_s = sum(row["acquisition_s"] for row in stepped_rows)
    multisine_time_s = multisine_rows[0]["acquisition_s"]
    metadata = {
        "data_kind": "simulated_not_hardware_measurements",
        "network": "10 ohm series with (100 ohm parallel 100 uF)",
        "methods": ["four-cycle stepped sine", "four-second equal-phase multisine"],
        "sample_rate_hz": SAMPLE_RATE_HZ,
        "frequencies_hz": FREQUENCIES_HZ.tolist(),
        "per_tone_current_peak_a": CURRENT_PEAK_A,
        "voltage_noise_std_v": VOLTAGE_NOISE_STD_V,
        "current_noise_std_a": CURRENT_NOISE_STD_A,
        "random_seed": RANDOM_SEED,
        "stepped_acquisition_s": stepped_time_s,
        "multisine_acquisition_s": multisine_time_s,
        "acquisition_only_speedup": stepped_time_s / multisine_time_s,
        "stepped_peak_current_a": stepped_rows[0]["total_current_peak_a"],
        "multisine_peak_current_a": multisine_rows[0]["total_current_peak_a"],
        "multisine_rms_current_a": multisine_rows[0]["total_current_rms_a"],
        "multisine_crest_factor": multisine_rows[0]["crest_factor"],
        "excluded": ["transients", "settling", "front-end limits", "quantization", "calibration", "battery behavior", "repeated trials"],
        "interpretation": "Equal per-tone excitation; multisine total peak and RMS are higher and are reported.",
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=2) + "\n")

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(2, 2, figsize=(12, 8), layout="constrained")
    colors = {"stepped_sine": "#16374a", "equal_phase_multisine": "#008b87"}

    for method in colors:
        method_rows = [row for row in rows if row["method"] == method]
        frequencies = np.array([row["frequency_hz"] for row in method_rows])
        estimates = np.array([row["estimate_real_ohm"] + 1j * row["estimate_imag_ohm"] for row in method_rows])
        references = impedance(frequencies)
        axs[0, 0].semilogx(frequencies, abs(estimates), "o", color=colors[method], label=method.replace("_", " "))
        axs[0, 1].semilogx(frequencies, np.angle(estimates, deg=True), "o", color=colors[method], label=method.replace("_", " "))
        axs[1, 0].semilogx(frequencies, [row["complex_error_pct"] for row in method_rows], "o-", color=colors[method], label=method.replace("_", " "))
        if method == "stepped_sine":
            axs[0, 0].semilogx(frequencies, abs(references), "--", color="#777777", label="ideal RC model")
            axs[0, 1].semilogx(frequencies, np.angle(references, deg=True), "--", color="#777777", label="ideal RC model")

    axs[0, 0].set(title="Magnitude", xlabel="Frequency (Hz)", ylabel="|Z| (ohm)")
    axs[0, 1].set(title="Phase", xlabel="Frequency (Hz)", ylabel="Phase (degrees)")
    axs[1, 0].set(title="Complex impedance error", xlabel="Frequency (Hz)", ylabel="Relative error (%)")
    bars = axs[1, 1].bar(["Stepped sine", "Multisine"], [stepped_time_s, multisine_time_s], color=[colors["stepped_sine"], colors["equal_phase_multisine"]])
    axs[1, 1].set(title=f"Acquisition only ({stepped_time_s / multisine_time_s:.3f}x ratio)", ylabel="Seconds")
    axs[1, 1].bar_label(bars, fmt="%.3f s", padding=3)
    for ax in axs.flat:
        ax.grid(alpha=0.2)
    for ax in axs[:1, :].flat:
        ax.legend(fontsize=8)
    axs[1, 0].legend(fontsize=8)
    fig.suptitle("OverseerBMS Day 2 | RC simulation with equal per-tone current\nSIMULATION ONLY — noise and timing assumptions are illustrative")
    fig.savefig(output / "comparison.png", dpi=170)
    plt.close(fig)

    max_error = max(row["complex_error_pct"] for row in rows)
    print("PASS: noise-free stepped and multisine phasors match the RC model.")
    print(f"Stepped acquisition: {stepped_time_s:.3f} s; multisine acquisition: {multisine_time_s:.3f} s.")
    print(f"Acquisition-only speed ratio: {stepped_time_s / multisine_time_s:.3f}x.")
    print(f"Maximum noisy complex error in this seeded run: {max_error:.3f}%.")
    print(f"Multisine peak/RMS current: {metadata['multisine_peak_current_a'] * 1e3:.3f}/"
          f"{metadata['multisine_rms_current_a'] * 1e3:.3f} mA; crest factor {metadata['multisine_crest_factor']:.3f}.")
    print(f"Saved simulated results to {output}")


if __name__ == "__main__":
    main()
