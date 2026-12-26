# BMW MS41: knock control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Hardware
- Chain from sensor to retard
- Index and cylinder
- Detection window
- Thresholds and noise reference
- Minimum load
- Retard steps, recovery and limit
- Learning
- Tip-in and rpm changes
- Diagnosis
- Table sizes and axes
- What a log shows
- Tuning order
- Flaws to look for

Values are from one image per family. The two ID60 images agree on everything here. ID42 (Alpina B3 3.2) and ID12 (M3) share most knock values; ID41 and ID59 share all but the limit of retard; ID60 has its own. ID43 and ID85: items in the definition, no image, untested.

## Hardware

- Two sensors on the intake side of the block. Sensor 1 hears cylinders 1 to 3, sensor 2 cylinders 4 to 6. Sensor 2 has the shorter cable. Bolt torque is 20 Nm. [train: 49, 61]
- Swapped plugs do not stop knock control; they make it listen at the wrong place, so knock is missed or put on the wrong cylinder. [assumed: follows from the cylinder split / unplug one sensor and see which side reacts]
- Knock control acts per cylinder. On a sensor fault the ECU goes to conservative timing without knock control. [train: 49, 55]
- Byte 5 (offset 0x0005) bit 7 switches knock control on; it is set in every image. The same byte codes the gearbox. A gearbox code written as 0x00, 0x2B or 0x2C instead of 0x80, 0xAB or 0xAC also switches knock control off. The names in this one definition are the only source. [dio: ID41/Byte 5 - Transmission (new), ID60/Byte 5 - Transmission (new)] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] See [software.md](software.md).

## Chain from sensor to retard

1. The signal is measured only inside a crank angle window per cylinder.
2. It is compared with a noise reference times a threshold factor per cylinder.
3. Above the threshold the cylinder is retarded by a step; without knock it recovers slowly.
4. The retard is limited by a map times a coolant weight.
5. Learned per-cylinder values carry over.

[assumed: built from item names and descriptions; no source shows the code / log per-cylinder retard with a provoked knock event]

## Index and cylinder

Tables with index 0 to 5 follow the firing order: 0 = cylinder 1, 1 = 5, 2 = 3, 3 = 6, 4 = 2, 5 = 4. [xdf: id_fac_knk_*, id_knkwb_*, id_knkwe_*] [train: 53]

- Rustle's definition of these tables disagrees: other cylinder labels, and 0.375 degrees per step for the windows. The XDF and Diolum agree with each other, and 6 degrees per step equals one tooth of the 60-2 wheel. Use the XDF names. [rr: ID41/Knock Detection*] [dio: ID41/Knock Detection Window*]

## Detection window

`id_knkwb_0__n__maf` to `id_knkwb_5__n__maf` ("Knock Detection Window - Start - Cylinder 1" and so on) and `id_knkwe_0__n__maf` to `id_knkwe_5__n__maf` (end). 16x4, u8, 6 degrees crank per step after TDC of that cylinder. [dio: ID41/Knock Detection Window*]

| Image | Start | End |
|---|---|---|
| ID41-328i, ID59 | 0-24, cylinders 2 and 4 6-30 | 30-78 |
| ID60-328i, ID60-528i | 6-30 | 42-78 |
| ID42-alpina, ID12-M3 | 6-18 | 48-72 |

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

- Move the window only with a reason you can measure. Valve closing noise from other cams can fall inside it; then narrow the end in the affected rpm rows rather than raising the threshold everywhere.

## Thresholds and noise reference

- `id_fac_knk_0__n__maf` to `id_fac_knk_5__n__maf` ("Knock Detection Threshold - Multiplicative Factor - Cylinder 1" and so on), raw / 32. Images hold 1.25 to 2.53. Higher is less sensitive. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- `id_add_knk__n` ("Knock Detection - Reference Offset (vs RPM) (new)") adds 0.2 V at low rpm, falling to 0 from 3008 rpm, the same in all images. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- `ip_nl_sp__n` ("Knock Detection - Reference Level Initial (vs RPM) (new)") 0.12 V at 640 rpm to 0.8 V from 4000 rpm. The reference is held between `c_nl_min` ("Knock - Reference Lower Limit (new)") 0.1 V and `c_nl_max` ("Knock - Reference Upper Limit (new)") 1.8 V. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- `ip_gain_knk__n` ("Knock Sensor - Satellite Gain Factor (vs RPM) (new)") falls with rpm: 0.40 to 0.05 (ID41, ID59), 0.45 to 0.05 (ID60), 0.40 to 0.04 (ID42, ID12). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- A louder engine (forged pistons, solid mounts, other cams) raises the reference itself, because the reference follows the noise, up to `c_nl_max`. [assumed: from the filter and limit items / log the knock reference] If knock is then reported at light load with no real knock, raise the factor by 10 to 20 percent in those cells of the affected cylinder only, and prove it with an external knock microphone.
- A dead sensor and a very quiet engine look alike in the retard: zero. Zero retard is not proof of no knock.

## Minimum load

`ip_maf_min_knk__n__tco` ("Knock Detection - Min. Load", 8x4, mg/stroke). Knock control works only above it.

| Coolant | Range over rpm, all images |
|---|---|
| 30 C | 425-474 |
| 60 C | 272-370 |
| 90 C | 174-262 |
| 110 C | 142-196 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- At 90 C the threshold is highest at 6016 rpm (262 mg in every image). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- The training text says active above 35 C and under load. The table has no hard coolant limit: it asks for more load when cold. On a cold engine at 30 C knock control is blind below about 425 mg. [train: 55] [bin: ID41-328i]
- Light-load knock with much advance (75-125 mg in the ID12 base map) lies below the threshold: MS41 will not see it.

## Retard steps, recovery and limit

| Item | ID41, ID59, ID60 | ID42, ID12 |
|---|---|---|
| `id_iga_dec_knk_1__n` ("Knock Retard - Step Size (Regular Intensity)") | 3.0 | 3.0, 3.375 from 3808 rpm |
| `id_iga_dec_knk_2__n` ("Knock Retard - Step Size (Higher Intensity)") | 4.5 | 4.5 |
| `id_iga_inc_knk__n` ("No Knock Advance - Step Size"), degrees per 720 crank, 480 rpm | 0.078 | 0.20 |
| same, 3008 rpm | 0.038 | 0.040 |
| same, 6016 rpm | 0.0088 | 0.0088 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- The training text also names 3 degree steps per cylinder. [train: 55]
- Recovery is slow. One 3 degree step needs about 79 engine cycles at 3008 rpm (3 s) and about 340 cycles at 6016 rpm (7 s). One knock event at high rpm costs that cylinder timing for the rest of the pull. [assumed: one step per 720 degrees, as the unit says / log a cylinder after one event]
- So in a dyno pull, retard at 6000 rpm may come from knock at 4500 rpm. Find where it first steps, not where it is largest.
- Upper limit of retard: `ip_iga_max_knk__n__maf` ("Max. Knock Retard (Lambda) (new)") and, for the variant without lambda control, `ip_iga_max_knk_cat_var__n__maf` ("Max. Knock Retard"; in ID41, ID42, ID60, ID43, ID85). [dio: ID41/Max. Knock Retard*, ID59/Max. Knock Retard*]

| Image | Range | At 6016 rpm, lowest to highest load |
|---|---|---|
| ID41-328i | 0 to -17.25 | 0 to -8.25 |
| ID59 | 0 to -15.75 | 0 to -8.25 |
| ID60-328i | -5.25 to -18 | -5.25 to -7.9, -9.0 at 425 mg |
| ID42-alpina, ID12-M3 | -6 to -16.1 | -14.25 to -15.75 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- The limit is multiplied by a coolant weight, `ip_iga_tco_fac_knk__tco` ("Max. Knock Retard (ECT)"): 0 at 0 C, about 0.6 at 60 C, 0.7 at 80 C, 0.8 at 95 C, 1.0 at 115 C. At 90 C an ID41 can pull only about 6.3 degrees at 6016 rpm. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- The meaning is disputed. The XDF calls both maps the limp-home ignition angle of knock control, used when knock control cannot work; Rustle calls the first the maximum retard due to knock. [xdf: ip_iga_max_knk__n__maf, ip_iga_max_knk_cat_var__n__maf] [rr: ID41/Max. Knock Retard] Both can be true. [assumed: a limit that is applied in full on a sensor fault / log spark with one knock sensor unplugged]
- Do not zero these maps in either reading: you lose the protection on a sensor fault or the ability to retard.
- In the ID42-alpina image the two maps differ (the one without lambda control allows only 0 to -8.25 at 6016 rpm). Edit both. [bin: ID42-alpina]
- "Knock - Max Cylinder Retard Deviation From Average (new)" 4.875 degrees (in ID41 the same value stands under `c_iga_knk_dif_max_min`, "Knock - Idle Error Factor (new)"). By its title one cylinder may not sit further than this from the average; the XDF calls it the largest difference between maximum and minimum angle for knock adaptation. [xdf: c_iga_knk_dif_max_min] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## Learning

- The ECU keeps six learned grids, one per cylinder, 16 rpm x 4 load, on the knock axes: RAM from 0xD840, 0x40 bytes each, (raw - 128) x 0.375 degrees. [repo: jjshoots/e36cli/research/ms41-data.md]
- Read them before a session and after it. They show which cylinder and which cell keeps knocking, which the live channel cannot. An unchanged grid proves nothing: when the DME writes to it is open, see the 129.75 C question below. The address was not checked on a car.
- Learning needs load above `id_maf_min_knk_ad__n` ("Knock Adaptation - Min. Load (vs RPM) (new)"): 234 to 289 mg (ID41, ID59, ID60), 251 flat (ID42, ID12). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- Old cells carry over to a new spark file [assumed: stored retard is added to the new map / read the grid after flashing]. Clear the adaptations after a spark change; see [flashing.md](flashing.md).
- **Open question, do not build a diagnosis on it:** `c_tco_ad_min_knk` ("Knock Adaptation - Min. ECT (new)") is 129.75 C and `c_tco_ad_max_knk` ("Knock Adaptation - Max. ECT (new)") 132 C (ID42, ID12: 135 C).
  - The numbers are certain: the neighbouring idle pair decodes to 81.75 and 110.25 C with the same scaling. [dio: ID41/Knock Adaptation - Min. ECT (new), ID41/Idle Air Adaptation - Min. ECT (new), ID41/Idle Air Adaptation - Max. ECT (new)] [bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]
  - The XDF ties the first to "RON knock adaptation" and the second to "knock control adaptation" in general. [xdf: c_tco_ad_min_knk, c_tco_ad_max_knk] That one text is the only source. Nothing shows how the two are compared, or what "RON adaptation" covers.
  - Read as a plain window, one adaptation would run between 129.75 and 132 C only, so in practice never. Which one, the per-cylinder grids or a common octane value, is not documented. The wiki says MS41 does learn the octane quality. [wiki: Siemens MS41#Ignition]
  - To settle it read 0xD840 before and after a pull with knock at normal coolant temperature. Until then tell nobody that adaptation is off, and nobody that the ECU will learn the fuel.
- The RON items next to it: limits `c_iga_max_ad` ("Knock - Offset Adaptation Low Threshold (new)") -0.375 and `c_iga_min_ad` ("Knock - Offset Adaptation High Threshold (new)") 0 degrees (ID42, ID12: -4.875 and -1.875), delays `c_cycnr_ad_adc_knk` ("Knock - Offset Adaptation Delay (Up) (new)") and `c_cycnr_ad_rtd_knk` ("Knock - Offset Adaptation Delay (Down) (new)") 100 cycles, `c_iga_ad_dif_max` ("Knock - Retard Step (new)") 3 degrees. [xdf: c_iga_max_ad, c_iga_min_ad, c_cycnr_ad_adc_knk, c_cycnr_ad_rtd_knk, c_iga_ad_dif_max] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## Tip-in and rpm changes

- `id_pvs_grd_tra_knk__n` ("Detection - Tip-in for Knock Control (vs RPM) (new)"): 141 to 199 deg/s throttle (ID41, ID59, ID60), 59 to 141 (ID42, ID12). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- After a tip-in or a fast rpm change the detection runs in a dynamic mode. Duration `id_cycnr_n_grd_tra_knk__n` ("Knock Detection - Dynamic Mode Duration (vs RPM) (new)") is 6 to 30 and 0 from 4416 rpm (ID41, ID59, ID60), flat 30 (ID42, ID12). The threshold is multiplied by `c_fac_tra_knk` ("Knock - Dynamic Mode Factor (new)"), 1.03, so detection is hardly less sensitive in it. After a tip-in it lasts `id_fac_tra_cycnr_knk__n` ("Knock Control - Tip-in Duration (vs RPM) (new)"): 36 / 30 / 24 / 6 counts at 704 / 1216 / 2208 / 4224 rpm in every image. [xdf: c_fac_tra_knk, id_fac_tra_cycnr_knk__n] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- The preventive retard at tip-in is separate: `ip_iga_tra_knk__n__maf` ("Ignition Retard - Fast Increasing TPS (new)"), see [ignition.md](ignition.md). Boosted engines that knock only in the first moment of a pull need this map, not less base timing. [wiki: Siemens MS41#Anti-Jerk]

## Diagnosis

- Codes 57 and 59 are the two knock sensors; both count up in steps of 3 to 9. [dio: ID41/DTC 57, 59 - Debounce Step (new)] [dio: ID41/DTC 57, 59 - Confirmation Threshold (new)] Details on [dtc.md](dtc.md).
- The check runs from `c_n_min_knk_diag` ("Knock Sensor Diagnosis - Minimum RPM (new)"): 2496 rpm, ID60 2976 rpm. Idling does not prove the sensors [assumed: from the item name / unplug one sensor at idle and read codes]. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- `c_deac_fct` ("Knock - Mode Enable (new)") is 0 in all images. The XDF describes it as a function deactivation. Leave it at 0. [xdf: c_deac_fct] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## Table sizes and axes

| Table | Size | Load axis | Rpm axis |
|---|---|---|---|
| Windows, thresholds | 16x4 | `ldpm_maf_1_9` ("Knock Tables X Axis (Load)"): 223, 327, 425, 501 (ID41, ID59, ID60); 251, 327, 425, 550 (ID42, ID12) | `ldpm_n_2_9` ("Knock Tables Y Axis (Engine Speed)"): 480 to 6240, 16 points |
| Learned grid | 16x4 | same | same |
| Maximum retard | 8x4 | 196 (ID42, ID12: 202) to 523 | 640 to 6016 |
| Minimum load | 8x4 (coolant) | - | 640 to 6016 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- Points 11 and 12 of the rpm axis are 4000 and 4416, in ID42 and ID12 3904 and 4512. [bin: ID41-328i, ID42-alpina, ID12-M3]
- Eighteen window and threshold tables share the load axis; more tables share the rpm axis. Changing one point changes all of them, and the learned cells keep their old numbers in the new places. Clear the adaptation after such a change.
- With a raised rev limit the last rpm row (6240) is assumed to hold above it, and with boost the last load column (501 or 550 mg), not proven [assumed: usual end-of-axis behaviour / a source or test on MS41]. Set both for the worst case.

## What a log shows

- The logger channel named "Knock Retard" at 0xE98D behaves like the live spark angle, not like retard, in the logs of one ID59 car. See [ignition.md](ignition.md). [log: car-coldstart.csv]
- The byte 0xE9D9 stands at raw 0 at rest, which the (raw - 128) formula shows as -48 degrees. That is an empty value, not 48 degrees of retard. [log: car-coldstart.csv] [repo: jjshoots/e36cli/car/research/session3-coldstart.md]
- Evidence for knock: spark that falls below the calculated target by 3 or 4.5 degree steps, an external microphone, and new cells in the learned grids at 0xD840. A grid without new cells does not rule knock out.

## Tuning order

1. Sensors: right plugs on the right sensors, 20 Nm, no code 57 or 59 after a run above 3000 rpm.
2. Clear adaptations, log a pull, read the learned grids.
3. One cylinder in many cells: look at that cylinder (injector, plug, coolant, deposit) before timing. All cylinders in the same cells: base timing or fuel in those cells.
4. Only at the start of a pull: tip-in retard map.
5. Leave about 2 degrees between the base map and the first knock on the worst fuel and heat you expect. Do not use knock control as the timing map: with this recovery rate it costs more than it gives.

## Flaws to look for

- Threshold factors raised across the whole table to silence knock control.
- Maximum retard zeroed or left at 0 at 6016 rpm / 196 mg while the engine now makes load there.
- Only one of the two maximum-retard maps edited.
- Windows entered with Rustle's scaling or cylinder labels.
- Knock at light load or cold blamed on the ECU: it is below the minimum load.
- "Adaptation is disabled" or "the ECU will adapt to the fuel" stated from the 129.75 C value. Neither is shown.
- Byte 5 bit 7 cleared by a gearbox recode.
- -48 degrees or 16 degrees "knock retard at idle" reported from a mislabelled channel.
- Old adaptation left in after a spark change.
- Knock axes moved without moving all eighteen tables.
