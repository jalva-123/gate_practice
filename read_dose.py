import array
import csv
import matplotlib.pyplot as plt

mhd_path = "output/water_dose_dose.mhd"
raw_path = "output/water_dose_dose.raw"

element_type = "MET_DOUBLE"
with open(mhd_path, "r") as f:
    for line in f:
        if line.startswith("ElementType"):
            element_type = line.split("=")[1].strip()

type_map = {
    "MET_DOUBLE": ("d", 8),
    "MET_FLOAT": ("f", 4),
    "MET_INT": ("i", 4),
}
typecode, byte_size = type_map.get(element_type, ("d", 8))

values = array.array(typecode)
with open(raw_path, "rb") as f:
    data = f.read()
    count = len(data) // byte_size
    values.frombytes(data[: count * byte_size])

print("Slice | Depth (mm) | Dose value")
print("------+------------+-------------------------")
for i, val in enumerate(values):
    depth_mm = (i + 0.5) * 5.0
    print(f"{i + 1:5d} | {depth_mm:10.1f} | {val:.6e}")

depths_mm = [(i + 0.5) * 5.0 for i in range(len(values))]

plt.figure()
plt.plot(depths_mm, list(values), marker="o")
plt.xlabel("Depth (mm)")
plt.ylabel("Dose")
plt.title("Depth-Dose in Water Phantom")
plt.grid(True)
plt.tight_layout()
plt.savefig("output/depth_dose.png", dpi=150)
print("Saved output/depth_dose.png")

