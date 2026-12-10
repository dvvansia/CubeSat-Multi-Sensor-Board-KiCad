# Datasheet references (Project 05)

The three sensor datasheets were downloaded from the manufacturers on 2026-12-10. The other three PDFs were copied
read-only from Project 04. All of them are stored in `02_Datasheets`.

| Part | Manufacturer | Document | Local file | Source URL | Used for |
|---|---|---|---|---|---|
| BME280 | Bosch Sensortec | BST-BME280-DS001-23, Revision 1.23 (01/2022) | `Bosch_BME280_DS002.pdf` | https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bme280-ds002.pdf | U1: pin-out, I2C/SPI selection by CSB, I2C address by SDO, supply ranges, current consumption, LGA-8 package and land pattern, decoupling |
| BMI088 | Bosch Sensortec | BST-BMI088-DS000-19, Revision 1.9 (01/2024) | `Bosch_BMI088_DS001.pdf` | https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmi088-ds001.pdf | U2: pin-out, PS (protocol select), SPI timing and read format, accel SPI start-up, INT pins, current consumption, LGA-16 package and land pattern, layout notes |
| TMP117 | Texas Instruments | SNOSD82D, revised September 2022 | `TI_TMP117.pdf` | https://www.ti.com/lit/ds/symlink/tmp117.pdf | U3: DRV (WSON-6) pin-out, ADD0 address table, ALERT open-drain output, supply current, land pattern (p.41), thermal layout guidance |
| DMG2301L | Diodes Inc. | DS37540 Rev. 4-2, June 2021 | `Diodes_DMG2301L.pdf` | https://www.diodes.com/assets/Datasheets/DMG2301L.pdf | Q1: -20 V, VGS +/-8 V, RDS(on) 150 mOhm max at -2.5 V, SOT-23 pin-out |
| GH series | JST | GH connector catalogue | `JST_GH_Connector.pdf` | https://www.jst-mfg.com/product/pdf/eng/eGH.pdf | J2: 1.25 mm pitch, 1 A / 50 V, -40 to +105 C, BM15B-GHS-TBT header, GHR-15V-S housing |
| XH series | JST | XH connector catalogue | `JST_XH_Connector.pdf` | https://www.jst-mfg.com/product/pdf/eng/eXH.pdf | J1: 2.50 mm pitch, B2B-XH-A header, XHP-2 housing |

Passive parts (R, C) are generic thick-film resistors and X7R MLCCs. Pick exact part numbers when ordering, and
check the DC-bias derating of C1.

The datasheet PDFs are copyrighted by their vendors, so keep them out of any public repository.
