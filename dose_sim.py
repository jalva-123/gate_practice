import opengate as gate

if __name__ == "__main__":
    sim = gate.Simulation()
    sim.output_dir = "output"

    cm = gate.g4_units.cm
    mm = gate.g4_units.mm
    MeV = gate.g4_units.MeV
    Bq = gate.g4_units.Bq
    s = gate.g4_units.s

    sim.physics_manager.physics_list_name = "G4EmStandardPhysics_option4"

    water = sim.add_volume("Box", name="water_phantom")
    water.size = [10 * cm, 10 * cm, 10 * cm]
    water.translation = [0, 0, 5 * cm]
    water.material = "G4_WATER"

    source = sim.add_source("GenericSource", name="pet_gamma")
    source.particle = "gamma"
    source.energy.mono = 0.511 * MeV
    source.direction.type = "momentum"
    source.direction.momentum = [0, 0, 1]
    source.activity = 10000 * Bq

    sim.run_timing_intervals = [[0, 1 * s]]

    dose = sim.add_actor("DoseActor", name="dose_actor")
    dose.attached_to = "water_phantom"
    dose.size = [1, 1, 20]
    dose.spacing = [10 * cm, 10 * cm, 5 * mm]
    dose.output_filename = "water_dose.mhd"
    dose.dose.active = True

    stats = sim.add_actor("SimulationStatisticsActor", name="stats")
    sim.run()
    print(stats)



