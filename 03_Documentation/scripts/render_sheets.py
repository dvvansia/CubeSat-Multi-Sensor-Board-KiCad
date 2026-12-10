"""Render every page of the exported schematic PDF to PNG (05_Results/screenshots/*_schematic.png)."""
import os, sys, pymupdf
root = sys.argv[1]
names = ["00_ROOT", "01_POWER_INPUT", "02_ENVIRONMENTAL_SENSOR", "03_INERTIAL_SENSOR", "04_TEMPERATURE_SENSOR",
         "05_COMMUNICATION_INTERFACE", "06_OBC_INTERFACE"]
d = pymupdf.open(os.path.join(root, "04_Exports", "CubeSat_Multi_Sensor_Schematic.pdf"))
for i, p in enumerate(d):
    p.get_pixmap(dpi=150).save(os.path.join(root, "05_Results", "screenshots", names[i] + "_schematic.png"))
print("rendered", d.page_count, "pages")
