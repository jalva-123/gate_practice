import array
import csv
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

OUT_DIR = Path("output")

TYPE_MAP = {
    "MET_DOUBLE": ("d", 8),
    "MET_FLOAT": ("f", 4),
    "MET_INT": ("i", 4),
}

REF_DENSITY_G_CM3 = {
    "G4_WATER": 1.00,
    "G4_BONE_COMPACT_ICRU": 1.85,
    "G4_LUNG_ICRP": 0.26,
    "G4_ADIPOSE_TISSUE_ICRP": 0.92,
}


def parse_mhd_header(mhd_path: Path):
    meta = {}
    with open(mhd_path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if "=" not in line:
                continue
            k, v = [x.strip() for x in line.split("=", 1)]
            meta[k] = v
    raw_name = meta["ElementDataFile"].split()[-1]
    raw_path = mhd_path.parent / raw_name
    elem_type = meta.get("ElementType", "MET_DOUBLE")
    spacing = [float(x) for x in meta.get("ElementSpacing", "1 1 5").split()]
    return raw_path, elem_type, spacing


def read_mhd_array(mhd_path: Path):
    raw_path, elem_type, spacing = parse_mhd_header(mhd_path)
    typecode, byte_size = TYPE_MAP.get(elem_type, ("d", 8))
    vals = array.array(typecode)
    with open(raw_path, "rb") as f:
        data = f.read()
    count = len(data) // byte_size
    vals.frombytes(data[: count * byte_size])
    return np.asarray(vals, dtype=np.float64), spacing


def convert_dm_to_dw_proxy(dose_medium: np.ndarray, spr_medium_to_water: float) -> np.ndarray:
    """Multiply D_m by a documented stopping-power/energy-absorption ratio only for D_w comparison."""
    return dose_medium * spr_medium_to_water


def main():
    manifest = OUT_DIR / "convergence_manifest.csv"
    rows = []
    with open(manifest, "r", newline="") as f:
        for r in csv.DictReader(f):
            rows.append((int(r["N"]), r["material"], r["dose_mhd"], r["unc_mhd"]))
    rows.sort(key=lambda x: x[0])

    Ns, roi_rel_errs = [], []
    fig, (ax_dd, ax_conv) = plt.subplots(1, 2, figsize=(11, 4.5))

    for n, mat, d_name, u_name in rows:
        dose, spacing = read_mhd_array(OUT_DIR / d_name)
        rel_unc, _ = read_mhd_array(OUT_DIR / u_name)

        dz = spacing[2] if len(spacing) >= 3 else 5.0
        depths_mm = (np.arange(len(dose)) + 0.5) * dz

        valid = np.isfinite(dose) & np.isfinite(rel_unc) & (dose > 0)
        abs_sigma = np.where(valid, dose * rel_unc, 0.0)

        ax_dd.errorbar(
            depths_mm[valid],
            dose[valid],
            yerr=abs_sigma[valid],
            marker="o",
            capsize=2,
            label=f"N={n} ({mat})",
        )

        mean_rel = float(np.mean(rel_unc[valid])) if np.any(valid) else np.nan
        rho_ref = REF_DENSITY_G_CM3.get(mat, np.nan)
        Ns.append(n)
        roi_rel_errs.append(mean_rel)
        print(f"N={n:7d} | mat={mat} (ref_rho={rho_ref}) | mean ROI rel_unc={mean_rel:.4f}")

    ax_dd.set_xlabel("Depth (mm)")
    ax_dd.set_ylabel("Dose (D_m convention)")
    ax_dd.set_title("Depth-Dose with Per-Box 1-sigma Bars")
    ax_dd.grid(True)
    ax_dd.legend()

    Ns_arr = np.asarray(Ns, dtype=np.float64)
    errs_arr = np.asarray(roi_rel_errs, dtype=np.float64)
    mask = np.isfinite(errs_arr) & (errs_arr > 0)
    if np.sum(mask) >= 2:
        slope, _ = np.polyfit(np.log10(Ns_arr[mask]), np.log10(errs_arr[mask]), 1)
        ax_conv.loglog(Ns_arr[mask], errs_arr[mask], "o-", label=f"Observed (slope={slope:.2f})")
        ref = errs_arr[mask][0] * (Ns_arr[mask] / Ns_arr[mask][0]) ** (-0.5)
        ax_conv.loglog(Ns_arr[mask], ref, "--", label="Ideal 1/sqrt(N) (-0.50)")
        print(f"Log-log convergence slope: {slope:.3f} (target ~ -0.50)")

    ax_conv.set_xlabel("Primary Histories N")
    ax_conv.set_ylabel("Mean ROI Relative Uncertainty")
    ax_conv.set_title("Monte Carlo Convergence")
    ax_conv.grid(True, which="both")
    ax_conv.legend()

    plt.tight_layout()
    out_png = OUT_DIR / "convergence_summary.png"
    plt.savefig(out_png, dpi=150)
    print(f"Saved {out_png}")


if __name__ == "__main__":
    main()
