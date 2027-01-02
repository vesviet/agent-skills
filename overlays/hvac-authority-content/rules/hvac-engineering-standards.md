# HVAC Engineering & Empirical Testing Standards

This rule establishes technical integrity, measurement protocols, and thermodynamic standards for all air conditioning analysis published on `hvac-portal`.

## 1. Energy Efficiency & CSPF Standards (TCVN 7830:2021)

All efficiency claims must align with National Standard **TCVN 7830:2021** (Air conditioners — Energy efficiency):
- **CSPF (Cooling Seasonal Performance Factor)**:
  $$\text{CSPF} = \frac{\text{CSTL}}{\text{CSEC}}$$
  - $\text{CSTL}$ (Cooling Seasonal Total Load): Total cooling load over 1,800 operating hours under standard Vietnam climate conditions (kWh).
  - $\text{CSEC}$ (Cooling Seasonal Energy Consumption): Total electrical energy consumed across the season (kWh).
- **TCVN 7830:2021 Efficiency Tiers (Ministry of Industry and Trade - MOIT, QĐ 3420/QĐ-BKHCN)**:
  - **5-star minimum CSPF** (by cooling capacity):
    - `< 15,000 BTU/h` (`< 4.5 kW`): $\text{CSPF} \ge 5.20$ (`4★ >= 4.80`, `3★ >= 3.60`, `2★ >= 3.40`, `1★ >= 3.10`).
    - `15,000 – < 24,000 BTU/h` (`4.5 – < 7.0 kW`): $\text{CSPF} \ge 5.00$ (`4★ >= 4.60`, `3★ >= 3.40`, `2★ >= 3.20`, `1★ >= 3.00`).
    - `24,000 – 41,000 BTU/h` (`7.0 – 12.0 kW`): $\text{CSPF} \ge 4.80$ (`4★ >= 4.40`, `3★ >= 3.20`, `2★ >= 3.00`, `1★ >= 2.80`).
  - Legacy note: `CSPF >= 4.20` was the superseded **TCVN 7830:2015** 5-star baseline (`< 15,000 BTU/h`). **TCVN 7830:2026** has been issued with stricter thresholds (`5★ >= 6.10` for `< 4.5 kW`); keep product `energyRating` aligned to **TCVN 7830:2021** until MOIT retail label transition takes effect, noting the 2026 standard as advisory.
  - Vietnam energy labels span **1–5 stars only** (never claim "6 stars" or "7 stars").
  - High-efficiency Inverter tier: $5.20 \le \text{CSPF} < 6.00$; Flagship Premium Inverter: $\text{CSPF} \ge 6.20$ (e.g., Daikin FTKZ, Panasonic XU/XZ).

## 2. Thermal Comfort Standards (ASHRAE 55-2023)

Content analyzing temperature and indoor air quality must ground recommendations in **ASHRAE 55-2023**:
- **Operating Temperature Range**: $25^\circ\text{C} - 27^\circ\text{C}$ for optimal energy-health balance in tropical climates.
- **Relative Humidity (RH)**: Must be maintained between $50\% - 60\%$. Technologies like Daikin Hybrid Cooling, Panasonic iAUTO-X with Humidity Sensor, and Dry dehumidification modes must be evaluated against this threshold.
- **Air Velocity**: Indoor draught velocity must stay within $0.15 - 0.25\text{ m/s}$ (Coanda 3D airflow or WindFree micro-holes) to prevent thermal discomfort.

## 3. Empirical Testing Protocols

Articles claiming real-world performance must specify measuring equipment and test conditions:
- **Power Consumption Measurement**: Continuous 8-hour overnight logging using electronic digital power meters (e.g., Hioki Power Meter, Sonoff/Tuya calibrated CT sensors). Report in **kWh/night** alongside ambient outdoor temperature ($32^\circ\text{C} - 36^\circ\text{C}$ day, $28^\circ\text{C} - 30^\circ\text{C}$ night).
- **Acoustic Noise Testing**: Sound pressure levels in dB(A) measured at 1 meter distance using calibrated sound level meters (e.g., RION NL-52). Quiet/Sleep modes under 20 dB(A) must be explicitly noted.
- **Circuit Protection (Super PCB)**: Voltage surge tolerance tests ($130\text{V} - 440\text{V}$) for grid fluctuations in suburban and coastal regions.
- **Corrosion Resistance**: Condenser coil protection (e.g., Golden Fin, BlueFin, Microchannel) validated against coastal salt-spray conditions.

Last updated: 2026-09-10
