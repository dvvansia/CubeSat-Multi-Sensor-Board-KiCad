# CubeSat Environmental & Inertial Sensor Board - design report (Project 05, v1.0)

Date: 2026-12-10. Tools: KiCad 9.0.7 (schematic, ERC, exports) and Python generator scripts.

> **Status:** this is an educational schematic-level design. ERC was run in kicad-cli and in the KiCad GUI, and the
> netlist was checked against the datasheets by script. There is **no PCB layout**, no prototype and no environmental
> testing. The design is **not flight qualified**.

## 1. Purpose

The board puts three sensors on one 3.3 V rail and brings them out to the On-Board Computer (OBC) on one locking
connector:

| Sensor | What it measures | Interface | Role in spacecraft monitoring |
|---|---|---|---|
| U1 Bosch BME280 | Temperature, barometric pressure, relative humidity | I2C, address 0x76 | Watches the internal environment during integration, storage, transport and launch-site work: humidity (condensation risk before thermal-vacuum tests and launch), pressure (venting during ascent and chamber pump-down) and board temperature. In orbit the pressure reading is below its 300 hPa range and is only useful as a "vented" flag. |
| U2 Bosch BMI088 | 3-axis acceleration (+/-3 to +/-24 g) and 3-axis angular rate (+/-125 to +/-2000 dps) | 4-wire SPI, 2 chip selects | Tumble-rate measurement after deployment (detumbling and ADCS health), launch and vibration event logging, and spin-rate checks during commissioning. The accelerometer's high range and vibration robustness suit the launch environment. |
| U3 TI TMP117 | Temperature, +/-0.1 C (-20 to +50 C), 16-bit | I2C, address 0x48 | Precision reference temperature for the thermal model, for compensating the other sensors (the BMI088 gyro bias drifts with temperature) and for housekeeping telemetry. ALERT gives the OBC an interrupt when a high or low limit is crossed, without polling. |

## 2. System architecture

![System architecture](System_Architecture.png)

The KiCad project is hierarchical: one ROOT sheet and six sub-sheets.

| Sheet | Content | Interface nets |
|---|---|---|
| 00 ROOT | Six sheet symbols, the I2C address map, a net summary and the sensors' roles | Joins ENV_SCL/ENV_SDA and TEMP_SCL/TEMP_SDA into I2C_SCL/I2C_SDA |
| 01 POWER_INPUT | J1 JST XH input, Q1 reverse-polarity P-FET, R1, C1 10 uF, C2 100 nF, JP1 OBC-power option, TP1/TP2, PWR_FLAGs | +3V3_SENSOR, GND, +3V3_OBC |
| 02 ENVIRONMENTAL_SENSOR | U1 BME280, C3/C4, JP2 (CSB to VDDIO), TP3/TP4 | ENV_SDA, ENV_SCL, BME280_CS |
| 03 INERTIAL_SENSOR | U2 BMI088, C5/C6, TP5 to TP11 | IMU_SCK, IMU_MOSI, IMU_MISO, IMU_CS_ACC, IMU_CS_GYRO, IMU_INT1, IMU_INT2 |
| 04 TEMPERATURE_SENSOR | U3 TMP117, C7, TP12 | TEMP_SDA, TEMP_SCL, TEMP_ALERT |
| 05 COMMUNICATION_INTERFACE | I2C pull-ups R2/R3, ALERT pull-up R4, CS pull-ups R5/R6, INT pull-downs R7/R8, J3 debug header | All buses |
| 06 OBC_INTERFACE | J2 JST GH 15-pin locking connector | All buses, +3V3_OBC, GND |

Power comes from the Project 03 PDU's SENSOR_3V3 output through J1. The OBC can power the board instead through J2
pin 1, but only if JP1 is closed (it ships open).

## 3. Sensor comparison

| | BME280 | BMI088 | TMP117 |
|---|---|---|---|
| Manufacturer | Bosch Sensortec | Bosch Sensortec | Texas Instruments |
| Quantity | T, P, RH | Acceleration + angular rate | Temperature |
| Range | -40 to +85 C, 300 to 1100 hPa, 0 to 100 %RH | +/-3/6/12/24 g; +/-125 to +/-2000 dps | -55 to +150 C |
| Headline accuracy | P +/-1.0 hPa, RH +/-3 %RH, T +/-0.5 C (0 to 65 C), typ | 16-bit outputs; offset and noise per datasheet | +/-0.1 C (-20 to +50 C) |
| Supply used here | VDD = VDDIO = 3.3 V (VDD 1.71-3.6 V) | VDD = VDDIO = 3.3 V (VDD 2.4-3.6 V) | V+ = 3.3 V (1.7-5.5 V) |
| Absolute max supply | 4.25 V | 4.0 V | 6 V |
| Interface chosen | I2C, 0x76 | SPI, mode 0/3, up to 10 MHz | I2C, 0x48 |
| Package | LGA-8, 2.5 x 2.5 mm | LGA-16, 3 x 4.5 mm | WSON-6 (DRV), 2 x 2 mm |
| Active current (typ) | up to 714 uA during a pressure conversion | accel 150 uA + gyro 5 mA | 135 uA during conversion |
| Sleep / low duty | 0.1 uA sleep | accel suspend 3 uA, gyro deep suspend < 5 uA | 3.5 uA at 1 Hz conversion |

The values above are taken from the datasheets in `02_Datasheets`. Check the conditions printed next to each value in
the datasheet before relying on it.

## 4. Pin configuration tables

All pin numbers were checked against the datasheet pin tables and then against the footprints by script (section 10).

### U1 BME280 (LGA-8)

| Pin | Name | Type | Connection | Why |
|---|---|---|---|---|
| 1 | GND | Power | GND | |
| 2 | CSB | Input | BME280_CS, tied to VDDIO through JP2 (bridged) | CSB high at power-up selects I2C. Cutting JP2 makes CSB available for SPI rework. |
| 3 | SDI | I/O | ENV_SDA (I2C data) | |
| 4 | SCK | Input | ENV_SCL (I2C clock) | |
| 5 | SDO | I/O | GND | Sets the I2C address to 0x76 |
| 6 | VDDIO | Power | +3V3_SENSOR, C4 100 nF | |
| 7 | GND | Power | GND | |
| 8 | VDD | Power | +3V3_SENSOR, C3 100 nF | |

### U2 BMI088 (LGA-16)

| Pin | Name | Type | Connection | Why |
|---|---|---|---|---|
| 1 | INT2 | I/O | No-connect flag | Second accelerometer interrupt, unused |
| 2 | NC | - | GND | The datasheet says to connect it to GND |
| 3 | VDD | Power | +3V3_SENSOR, C5 100 nF | |
| 4 | GNDA | Power | GND | |
| 5 | CSB2 | Input | IMU_CS_GYRO (R6 10k pull-up) | Gyroscope chip select, active low |
| 6 | GNDIO | Power | GND | |
| 7 | PS | Input | GND | PS = GND selects SPI |
| 8 | SCK | Input | IMU_SCK | |
| 9 | SDI | Input | IMU_MOSI | |
| 10 | SDO2 | Output | IMU_MISO | Gyroscope data out |
| 11 | VDDIO | Power | +3V3_SENSOR, C6 100 nF | |
| 12 | INT3 | I/O | IMU_INT2 (R8 100k pull-down) | First gyroscope interrupt |
| 13 | INT4 | I/O | No-connect flag | Second gyroscope interrupt, unused |
| 14 | CSB1 | Input | IMU_CS_ACC (R5 10k pull-up) | Accelerometer chip select, active low |
| 15 | SDO1 | Output | IMU_MISO | Accelerometer data out. SDO1 and SDO2 share MISO; each drives only while its own CS is low. |
| 16 | INT1 | I/O | IMU_INT1 (R7 100k pull-down) | First accelerometer interrupt |

KiCad's stock BMI088 symbol calls pin 2 "GNDA". The Bosch datasheet calls it NC with "connect to GND", so the custom
symbol follows the datasheet. The electrical result (pin 2 on GND) is the same.

### U3 TMP117 (WSON-6, DRV)

| Pin | Name | Type | Connection | Why |
|---|---|---|---|---|
| 1 | SCL | Input | TEMP_SCL | |
| 2 | GND | Power | GND | |
| 3 | ALERT | Open-drain output | TEMP_ALERT (R4 10k pull-up) | Limit or data-ready interrupt to the OBC |
| 4 | ADD0 | Input | GND | Sets the I2C address to 0x48 |
| 5 | V+ | Power | +3V3_SENSOR, C7 100 nF | |
| 6 | SDA | I/O | TEMP_SDA | |
| EP | Thermal pad | - | No land on the footprint | TI allows the pad to be left unsoldered or tied to GND. It is left off to reduce the heat path from the board copper into the die. |

### J2 OBC connector (JST GH BM15B-GHS-TBT, 1.25 mm, locking)

| Pin | Net | Pin | Net | Pin | Net |
|---|---|---|---|---|---|
| 1 | +3V3_OBC (via JP1) | 6 | IMU_SCK | 11 | IMU_CS_GYRO |
| 2 | GND | 7 | IMU_MOSI | 12 | IMU_INT1 |
| 3 | I2C_SCL | 8 | IMU_MISO | 13 | IMU_INT2 |
| 4 | I2C_SDA | 9 | GND | 14 | TEMP_ALERT |
| 5 | GND | 10 | IMU_CS_ACC | 15 | GND |
| MP | Mounting pads, no-connect | | | | |

The GND pins sit between the signal groups (I2C, SPI data, SPI control and interrupts) to give each group a nearby
return path in the harness.

### J3 debug header (1 x 12, 2.54 mm, do not fit for flight)

| Pin | Net | Pin | Net | Pin | Net |
|---|---|---|---|---|---|
| 1 | +3V3_SENSOR | 5 | TEMP_ALERT | 9 | IMU_CS_ACC |
| 2 | GND | 6 | IMU_SCK | 10 | IMU_CS_GYRO |
| 3 | I2C_SCL | 7 | IMU_MOSI | 11 | IMU_INT1 |
| 4 | I2C_SDA | 8 | IMU_MISO | 12 | IMU_INT2 |

### J1 power input (JST XH B2B-XH-A)

Pin 1 is +3V3_IN and pin 2 is GND.

## 5. I2C communication

**Shared bus.** The BME280 (0x76, SDO = GND) and the TMP117 (0x48, ADD0 = GND) have different addresses, so both sit
on one bus. On the ROOT sheet ENV_SCL/TEMP_SCL become I2C_SCL and ENV_SDA/TEMP_SDA become I2C_SDA. The other
addresses stay free: 0x77 (BME280 with SDO high) and 0x49 to 0x4B (TMP117 with ADD0 on V+, SDA or SCL).

**Speed.** Both parts support Fast-mode (400 kHz), so the bus is specified at up to 400 kHz.

**Pull-ups.** R2 (SCL) and R3 (SDA) are 2.2 kOhm to +3V3_SENSOR. They are the only I2C pull-ups on the bus; the OBC
must not add its own strong pull-ups.

- Minimum resistance (3 mA sink at VOL = 0.4 V): Rmin = (3.3 - 0.4) / 3 mA = **967 Ohm**.
- Maximum resistance for Fast-mode (rise time 300 ns, assumed bus capacitance Cb = 100 pF for the sensors, J2, J3 and a
  harness under 20 cm): Rmax = 300 ns / (0.8473 x 100 pF) = **3.54 kOhm**.
- 2.2 kOhm sits between the two limits and gives a rise time of about 186 ns at 100 pF.

**ALERT.** The TMP117 ALERT pin is open-drain, so R4 (10 kOhm) pulls TEMP_ALERT high. The OBC sees an active-low
interrupt. ALERT can be set in firmware to "alert" mode (limit crossed) or "therm" mode (hysteresis), or as a
data-ready flag.

**Firmware notes.**
- BME280: read the calibration (trimming) registers once at start-up and apply Bosch's compensation formulas. The raw
  ADC values are not usable on their own.
- TMP117: the result register is signed 16-bit with 7.8125 mC per LSB.

## 6. SPI communication

**Separate bus.** The BMI088 is on its own 4-wire SPI bus (IMU_SCK, IMU_MOSI, IMU_MISO). This keeps the 6-axis data,
which may be read at a few hundred Hz to kHz, off the shared I2C bus. PS = GND selects SPI. The datasheet allows up
to 10 MHz in SPI mode 0 or 3.

**Two chip selects.** The accelerometer (CSB1, IMU_CS_ACC) and gyroscope (CSB2, IMU_CS_GYRO) are separate devices in
one package. R5 and R6 (10 kOhm) keep both chip selects high (inactive) while the OBC is booting or its pins are
floating. SDO1 and SDO2 are joined into IMU_MISO; only the selected device drives it.

**Accelerometer start-up (from the datasheet).**
1. The accelerometer powers up in I2C mode. The OBC must give CSB1 one rising edge (for example a dummy read with
   IMU_CS_ACC) before it will answer SPI.
2. Every accelerometer SPI read returns one dummy byte before the real data, so read one extra byte.
3. The accelerometer starts suspended. Wait 1 ms after power-up, write ACC_PWR_CTRL (0x7D) = 0x04, then wait
   450 us before reading data.
4. The gyroscope starts in normal mode and has no dummy byte.

**Interrupts.** IMU_INT1 (accelerometer INT1) and IMU_INT2 (gyroscope INT3) go to J2. R7 and R8 (100 kOhm) hold them
low until firmware configures them as push-pull outputs, so the OBC never sees a floating input. Configure the pins as
push-pull, active-high outputs; in that mode the pull-downs only draw current while the line is high.

## 7. Power consumption

Supply: 3.3 V. Typical figures are from the datasheets at datasheet conditions. The worst case adds every pull-up
held low at the same time.

| Load | Typical | Worst case | Notes |
|---|---|---|---|
| BMI088 accelerometer | 0.15 mA | 0.15 mA | Normal mode |
| BMI088 gyroscope | 5.0 mA | 5.0 mA | Normal mode, the largest load on the board |
| BME280 | ~0.01 mA averaged | 0.714 mA | 0.714 mA only during a pressure conversion; 0.1 uA asleep |
| TMP117 | 0.0035 mA | 0.22 mA | 3.5 uA at 1 Hz conversions; 135 uA typ / 220 uA max while converting |
| I2C pull-ups R2, R3 | ~0.1 mA averaged | 3.0 mA | 1.5 mA each, only while a line is held low |
| ALERT pull-up R4 | 0 | 0.33 mA | Only while ALERT is asserted |
| CS pull-ups R5, R6 | ~0 | 0.66 mA | Only while a chip select is low |
| INT pull-downs R7, R8 | ~0 | 0.066 mA | 33 uA each while an interrupt is high |
| **Total** | **~5.5 mA (~18 mW)** | **~10.2 mA (~34 mW)** | |

Q1 drop: 10.2 mA x 0.15 Ohm = **1.5 mV** (RDS(on) is specified at VGS = -2.5 V; at VGS = -3.3 V it is lower). The
budget is dominated by the gyroscope. Putting the gyroscope into suspend or deep suspend when the ADCS does not need it
brings the board below 1 mA.

## 8. Bill of materials

Generated from the schematic by `kicad-cli sch export bom` (`04_Exports/CubeSat_Multi_Sensor_BOM.csv`).

| Refs | Qty | Value | Footprint | Manufacturer / MPN | Spec |
|---|---|---|---|---|---|
| C1 | 1 | 10 uF | C_1206_3216Metric | - | 10 uF 10 V X7R 1206 |
| C2-C7 | 6 | 100 nF | C_0603_1608Metric | - | 100 nF 16 V X7R 0603 |
| J1 | 1 | PWR_3V3_IN | JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical | JST B2B-XH-A / XHP-2 | 2-pin, 2.50 mm, 3 A |
| J2 | 1 | OBC_IF | JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical | JST BM15B-GHS-TBT / GHR-15V-S | 15-pin GH, 1.25 mm, locking, 1 A / 50 V, -40 to +105 C |
| J3 | 1 | DEBUG_BUS | PinHeader_1x12_P2.54mm_Vertical | - | 1x12 header, optional, do not fit for flight |
| JP1 | 1 | OPEN | SolderJumper-2_P1.3mm_Open | - | Copper only, ships open |
| JP2 | 1 | BRIDGED | SolderJumper-2_P1.3mm_Bridged | - | Copper only, ships bridged |
| Q1 | 1 | DMG2301L | SOT-23 | Diodes Inc. DMG2301L-7 | P-MOSFET -20 V, VGS +/-8 V, 150 mOhm max at -2.5 V |
| R1 | 1 | 10k | R_0603_1608Metric | - | Q1 gate to GND |
| R2, R3 | 2 | 2.2k | R_0603_1608Metric | - | I2C pull-ups |
| R4 | 1 | 10k | R_0603_1608Metric | - | ALERT pull-up |
| R5, R6 | 2 | 10k | R_0603_1608Metric | - | CS pull-ups |
| R7, R8 | 2 | 100k | R_0603_1608Metric | - | INT pull-downs |
| TP1-TP12 | 12 | net name | TestPoint_Pad_D1.5mm | - | Copper pads: +3V3_SENSOR, GND, ENV_SCL, ENV_SDA, IMU_SCK, IMU_MOSI, IMU_MISO, IMU_CS_ACC, IMU_CS_GYRO, IMU_INT1, IMU_INT2, TEMP_ALERT |
| U1 | 1 | BME280 | CubeSat_Sensors:Bosch_BME280_LGA-8_2.5x2.5mm_P0.65mm | Bosch Sensortec BME280 | T/P/RH sensor |
| U2 | 1 | BMI088 | CubeSat_Sensors:Bosch_BMI088_LGA-16_3x4.5mm_P0.5mm | Bosch Sensortec BMI088 | 6-axis IMU |
| U3 | 1 | TMP117AIDRVR | CubeSat_Sensors:TI_DRV0006B_WSON-6_2x2mm_P0.65mm_NoEPLand | Texas Instruments TMP117AIDRVR | +/-0.1 C temperature sensor |

Parts to buy: 3 ICs, 1 MOSFET, 7 capacitors, 8 resistors and 3 connectors (plus the GH and XH housings and crimps).
The jumpers and test points are copper only.

## 9. Sensor placement considerations (no PCB in this project)

1. **BMI088 near the board's mechanical centre and close to a mounting hole.** Mount the board rigidly so the IMU
   sees the spacecraft's motion and not board flexing. Keep it away from the board edge and the connectors, where
   harness forces bend the board.
2. **Follow Bosch's layout note for the BMI088.** The datasheet strongly recommends a wiring no-go area on the top
   layer under the sensor (no vias, tracks or other metal). Do not place it near stiffeners or screws that stress
   the PCB.
3. **Keep heat sources and switching parts away from all three sensors.** This board has no regulator, but the
   spacecraft may put DC/DC converters, reaction-wheel drivers or magnetorquers nearby. Keep them away from the IMU
   (vibration, magnetic and EMI coupling) and the temperature sensors.
4. **TMP117 thermal isolation.** Put U3 where it measures the structure it is meant to watch, on a small "island"
   with thin traces and slots around it if it must measure the air, or with a solid copper path to the mounting
   point if it must measure the structure. Keep it away from the gyroscope, which is the largest heat source on the
   board.
5. **BME280 vented.** The BME280 needs air access through its vent hole. Do not conformal-coat, pot or tape over it,
   keep liquids off it, do not use vapour-phase soldering (Bosch's handling notes), and shield it from strong light.
   Place it where the enclosure air reaches it and away from the gyroscope's heat.
6. **Decoupling capacitors next to the pins.** Put C3 to C7 within about 1-2 mm of their supply pins, with a via
   to the ground plane at each capacitor.
7. **Digital routing.** Run SPI on short, direct traces over a continuous ground plane and keep SCK away from the
   analog sensor area. Route the I2C pair together, and keep J2 close to the sensors so the harness, not the PCB,
   carries most of the length.
8. **Test points.** Put TP1 to TP12 on one edge where probes and a logic analyser can reach them after integration.
   Keep J3 accessible on the bench and leave it unfitted for flight.
9. **Mechanical.** Use the locking GH connector (J2) for the OBC harness and tie the harness down near the board.

## 10. Verification performed

| Check | Method | Result |
|---|---|---|
| Custom symbols and footprints | `check_lib.py` compares each custom part with KiCad's stock part and the datasheet | ALL OK. The Bosch footprints match KiCad's stock footprints exactly. The TMP117 pads are in the same positions as stock, with TI's land sizes and no EP land. |
| Pin-to-net mapping | `verify_nets.py` checks 106 expected pin-to-net connections, taken from the datasheets, against the netlist | 106/106 OK |
| Symbol pins vs footprint pads | `verify_nets.py`, every component | 36/36 OK |
| ERC (command line) | `kicad-cli sch erc` | 0 errors, 1 warning |
| ERC (KiCad GUI) | Eeschema, Inspect > Electrical Rules Checker | 0 errors, 1 warning (same warning) |

Library cross-check: `05_Results/library_crosscheck.txt`. Net and footprint check: `05_Results/net_and_footprint_check.txt`.

## 11. ERC report

Reports: `05_Results/ERC_report.rpt` (command line), `05_Results/ERC_report.json` and
`05_Results/ERC_report_KiCad_GUI.rpt` (saved from the GUI). Screenshot: `05_Results/screenshots/ERC_KiCad_GUI_result.png`.

**Result: 0 errors, 1 warning.**

The warning is `pin_to_pin`: "Pins of type Bidirectional and Power output are connected", between U1 BME280 pin 5
(SDO) and the PWR_FLAG on GND, on sheet 02 ENVIRONMENTAL_SENSOR.

This is expected. The BME280 datasheet requires SDO to be tied to GND to select address 0x76, and the symbol correctly
types SDO as bidirectional (it is the data output in SPI mode). KiCad warns because a bidirectional pin meets a power
net. The warning has **not** been suppressed or excluded, and the pin type was not changed to hide it.

KiCad's default ERC settings were used without changes. They include 4 tests that KiCad ignores by default.

## 12. Design limitations

- **Not flight qualified.** No radiation, vibration, thermal-vacuum or outgassing assessment has been done. The parts
  are commercial grade.
- **No PCB.** Placement is only described (section 9). No DRC has been run, because there is no layout.
- **No over-voltage clamp.** The BMI088's absolute maximum supply is 4.0 V. A PDU fault above that would damage it.
  The PDU's own regulation and protection are relied on.
- **No ESD protection array** on the J2 lines. Handle the board with ESD precautions, or add a low-capacitance TVS
  array in the next revision.
- **The BME280 cannot measure vacuum.** Its range ends at 300 hPa, so in orbit it only reports temperature and an
  out-of-range pressure.
- **The I2C pull-up values rest on an assumed bus capacitance** of 100 pF. Measure the rise time on the real harness
  and adjust R2/R3 if needed.
- **The TMP117 exposed pad is left unsoldered** (TI permits this). If the layout needs better mechanical attachment
  for vibration, add an EP land tied to GND or leave it floating.
- **Never close JP1 while J1 is powered.** That would connect the PDU output and the OBC supply together.
- **Two interrupts per sensor are unused** (BMI088 INT2 and INT4). They are flagged no-connect and can be brought out
  in a later revision.
- **Firmware is required** for the BMI088 accelerometer to start in SPI mode (section 6). Without it, the
  accelerometer will not answer.
- **The power figures are datasheet typicals**, not measurements.

## 13. Files

| Folder | Content |
|---|---|
| `00_Project` | `CubeSat_Multi_Sensor.kicad_pro`, ROOT `.kicad_sch`, six sheet files, `sym-lib-table`, `fp-lib-table` |
| `01_Libraries` | `CubeSat_Sensors.kicad_sym` (BME280, BMI088, TMP117) and `CubeSat_Sensors.pretty` (three footprints) |
| `02_Datasheets` | BME280, BMI088, TMP117, DMG2301L, JST GH, JST XH (see `Datasheet_References.md`) |
| `03_Documentation` | This report, `Datasheet_References.md`, `System_Architecture.svg/.png`, `scripts/` |
| `04_Exports` | `CubeSat_Multi_Sensor_Schematic.pdf` (7 pages), `svg/`, `CubeSat_Multi_Sensor.net`, `CubeSat_Multi_Sensor_BOM.csv` |
| `05_Results` | ERC reports, check reports, `library_views/`, `screenshots/` (KiCad GUI captures and PDF renders of every sheet) |

To rebuild everything, run `03_Documentation/scripts/build_all.sh` from Git Bash. It regenerates the libraries and
schematics, runs both checks and ERC, and re-exports the PDF, SVG, netlist and BOM.
