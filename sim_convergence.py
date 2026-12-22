import csv
from pathlib import Path
import opengate as gate

OUT_DIR = Path("output")
OUT_DIR.mkdir(parents=True, exist_ok=True)

HISTORY_COUNTS = [10_000, 50_000, 100_000]
MATERIAL = "G4_WATER"
TAG = "water"
ENERGY_MEV = 0.511


def run_once(n_events: int, material: str = MATERIAL, tag: str = TAG):
    sim = gate.Simulation()
    sim.output_dir = str(OUT_DIR)
    sim.physics_manager.physics_list_name = "G4EmStandardPhysics_option4"

    world = sim.volume_manager.get_volume("world")
    world.size = [0.5, 0.5, 0.5]
    world.material = "G4_AIR"

    phantom = sim.add_volume("Box", "phantom")
    phantom.mother = "world"
    phantom.size = [0.10, 0.10, 0.10]
    phantom.material = material

    src = sim.add_source("GenericSource", "gamma_src")
    src.particle = "gamma"
    src.energy.mono = ENERGY_MEV * gate.g4_units.MeV
    src.position.type = "point"
    src.position.translation = [0, 0, -0.06]
    src.direction.type = "momentum"
    src.direction.momentum = [0, 0, 1]
    src.number_of_primaries = n_events

    actor = sim.add_actor("DoseActor", "dose_actor")
    actor.attached_to = "phantom"
    actor.size = [1, 1, 20]
    actor.spacing = [0.10, 0.10, 0.005]
    actor.dose.active = True
    actor.dose_uncertainty.active = True
    actor.density.active = False

    prefix = f"{tag}_N{n_events}"
    actor.dose.output_filename = f"{prefix}_dose.mhd"
    actor.dose_uncertainty.output_filename = f"{prefix}_dose_uncertainty.mhd"

    print(f"[start] N={n_events} material={material} -> {prefix}", flush=True)
    sim.run(start_new_process=True)
    print(f"[done]  N={n_events}", flush=True)

    return (
        OUT_DIR / f"{prefix}_dose.mhd",
        OUT_DIR / f"{prefix}_dose_uncertainty.mhd",
    )


def main():
    manifest = OUT_DIR / "convergence_manifest.csv"
    with open(manifest, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["N", "material", "dose_mhd", "unc_mhd"])
        for n in HISTORY_COUNTS:
            d_path, u_path = run_once(n)
            writer.writerow([n, MATERIAL, d_path.name, u_path.name])
    print(f"Wrote {manifest}", flush=True)


if __name__ == "__main__":
    main()
