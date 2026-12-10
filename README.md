# CubeSat Environmental & Inertial Sensor Board (Project 05)

This is a KiCad 9 hierarchical schematic of a 3.3 V sensor board with three sensors and one OBC connector:

- Bosch BME280: temperature, pressure and humidity, on I2C at address 0x76.
- Bosch BMI088: 6-axis IMU, on SPI with separate accelerometer and gyroscope chip selects.
- TI TMP117: +/-0.1 C temperature sensor, on I2C at address 0x48, with an ALERT line.

The design is at schematic level only. There is no PCB layout and it is not flight qualified.

- Open `00_Project/CubeSat_Multi_Sensor.kicad_pro` in KiCad 9.
- Read `03_Documentation/CubeSat_Multi_Sensor_Design_Report.md` for the architecture, pin tables, I2C/SPI notes,
  power budget, BOM, placement guidance, ERC result and limitations.
- The schematic PDF is `04_Exports/CubeSat_Multi_Sensor_Schematic.pdf`.
- ERC: 0 errors and 1 documented warning (`05_Results/ERC_report.rpt`).
- Regenerate everything with `03_Documentation/scripts/build_all.sh` (Git Bash, with kicad-cli 9 on the PATH).
