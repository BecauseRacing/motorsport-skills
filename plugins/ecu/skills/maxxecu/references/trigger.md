# MaxxECU: trigger, home/cam sync and engine position

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How sync works
- 2. The settings page (Inputs > Trigger/Home inputs)
- 3. Sensor inputs: type, polarity, arming, pull-up, filters
- 4. Generic crank trigger systems
- 5. Home/cam modes and cam sync for sequential
- 6. Sync without a cam sensor: MAP sync and crank deceleration
- 7. Rotary, distributor and odd cylinder counts
- 8. First tooth angle, its sign, and the timing light
- 9. Trigger oscilloscope
- 10. Trigger logger and live channels
- 11. Capturing an unsupported pattern
- 12. Noise and interference
- 13. Trigger error codes
- 14. How the tune stores it
- 15. Flaws to look for
- 16. Fault table

Scope: crank and cam inputs, decoders, phase, setting the angle, and diagnosis. The
pattern and settings per engine are in [engines.md](engines.md). VVT cam position inputs
and cam control are in [airpath.md](airpath.md). Spark tables are in [ignition.md](ignition.md). Error code handling in
general is in [error-codes.md](error-codes.md).

## 1. How sync works

- Crank and cam patterns are decoded separately. The cam decoder looks for a unique pattern that happens once per cam
  turn. It does not need to see every cam tooth: the VW 1.8T cam decoder matches two consecutive teeth that are 25%
  shorter than the one before [help: settings-inputs-triggers].
- On a missing-tooth crank: at the first tooth after the gap, the ECU asks whether the cam pattern was matched within
  the last 360 crank degrees. If yes, that tooth becomes tooth 0 and fuel, dwell and spark start
  [help: settings-inputs-triggers].
- After sync, a missing-tooth decoder ignores the cam until it loses sync on the crank. It then needs a fresh cam match
  before it resyncs. A crank with even teeth needs a cam match all the time [help: settings-inputs-triggers].
- Most combinations have one sync point per 720 degrees, so a start can take up to two turns. GM LS 24x can sync at
  several points and starts faster, but needs tighter crank/cam angle relations [help: settings-inputs-triggers].
- In Sync = 0 means the decoder is not synced and no injector or coil fires [help: solutions_and_faq-trigger_problems].

Surprise: there is no custom wheel editor. An unlisted pattern needs a vendor decoder (section 11)
[help: solutions_and_faq-capture_trigger_signals].

## 2. The settings page (Inputs > Trigger/Home inputs)

The page is Inputs > Trigger/Home inputs, shortcut F11 [help: solutions_and_faq-trigger_problems]. Its sections are
below [help: settings-inputs-triggers].

| Section | Settings |
| --- | --- |
| Trigger input | Trig sensor type, Trigger polarity, Arming voltages (VR) or threshold voltages (digital), trigger pull-up resistor (digital) |
| Home input | HOME sensor type, Map dip threshold (MAP home only), HOME polarity, arming or thresholds, pull-up |
| Trigger decoder | Trigger system, Home signal, Cam signal position, teeth count, missing teeth, Tooth offset 1/2 and min difference (crank deceleration), Sync window size (Nissan CAS) |
| Advanced trigger options | unsynchronized start (missing tooth only), Advanced trigger options on/off, Trigger time tolerance and its sub-settings |
| Trigger angle, options | First tooth angle; Disable fuel, Disable ignition, Lock ignition angle, Ignition lock angle |

- "Disable fuel" kills injectors and fuel pump. "Disable ignition" kills coils. Both also block Diagnostics > Output
  test [help: settings-inputs-triggers].
- "Lock ignition angle" overrides every other timing value, cranking angles and corrections included. The same lock is
  on Ignition > Ignition settings [help: settings-inputs-triggers, settings-ignition-ignition_settings].
- Digital input functions can replace the pins: "Trigger, CAM/HOME" (home; the only sequential route on MINI, hall
  only), "Trigger, TRIGGER sensor" (crank), and "Trigger, HOME+CAM dual sensor, cam sensor" (third sensor, Audi
  5-cylinder and BMW S14)
  [help: input_functions-trigger_cam_or_home, input_functions-trigger_trigger_sensor, input_functions-trigger_dual_cam_plus_home_and_cam_sensor].

## 3. Sensor inputs: type, polarity, arming, pull-up, filters

**Trig sensor type** [help: settings-inputs-triggers]:
- Digital (hall, opto): square signal.
- VR-sensor, zero-crossing: the normal choice for VR. The edge is the 0 V crossing.
- VR-sensor, bipolar: triggers at the opposite threshold voltage, not at zero. Less precise. Only for wheels whose own
  help page says so. It does not fix trigger problems.
- HOME sensor type adds: MAP-sensor (section 6), "On digital input", and Not used. VR on HOME is not available on every
  ECU [help: settings-inputs-triggers].

**Polarity** picks the rising or falling edge. Rule: trigger on the shortest, most distinct edge
[help: solutions_and_faq-trigger_problems].
- VR: the edge that moves fastest through the gap. The help example is a VR that rises slowly and falls fast, so Falling
  [help: solutions_and_faq-trigger_problems].
- Digital: the scope often cannot show the right edge. Sometimes it should be the edge farthest from a crank edge,
  sometimes the decoder requires one, often it does not matter [help: solutions_and_faq-trigger_problems].
- Moving the home edge: on digital home sensors, flipping polarity moves the edge the ECU uses. Use it to move the home
  edge away from the crank gap or crank teeth
  [help: solutions_and_faq-trigger_problems, trigger_system-multitooth_plus_home].
- Falling = active level low, Rising = active level high [help: solutions_and_faq-capture_trigger_signals].
- Changing polarity on a VR moves the timing by a few degrees, depending on tooth count. Recheck with a timing light
  after any polarity change [pdf: v1 p25].

**Arming voltage (VR only)** is the level the signal must pass before the next zero crossing counts
[help: settings-inputs-triggers] [pdf: v1 p22].
- Manual table: four RPM points. Help: arm at about 50% of the highest voltage seen at that RPM
  [help: settings-inputs-triggers]. The V1 handbook says half of the lowest peak at that speed [pdf: v1 p22]. The vendor
  recommends the manual table [help: solutions_and_faq-trigger_problems].
- Automatic tracking: arms at 33% of the peak of the previous turns. Added in MTune 1.99
  [help: settings-inputs-triggers, solutions_and_faq-trigger_problems].
- Default table: 0.2, 0.4, 2.0, 2.0 V at 700, 1600, 4000, 4000 RPM; 98 of 166 base maps keep it
  [help: solutions_and_faq-trigger_problems] [maps: Trig voltage TrigVoltagePt].
- A strong signal allows a higher arm level and more noise immunity. Arming too high drops teeth: the logger then shows
  several short teeth merged into one long one [help: solutions_and_faq-trigger_problems].

**Threshold voltages (digital only)**: default 3.5 V rising / 2.0 V falling. Custom: rising at least 0.5 V above falling
and about 0.5 V under the real high level; example for a 1-3 V signal: 2.5 / 1.5 V [help: settings-inputs-triggers].
Contradiction: the scope text says digital inputs trigger at about 1.1 V [help: solutions_and_faq-trigger_problems].

**Pull-up**: internal pull-up, digital inputs only [help: settings-inputs-triggers]. Open-collector hall sensors need
it, for example the vendor's Honeywell cam sensor [help: wirings-connector_pinouts-triggers].

**Filters**:
- Advanced > Filters/error codes: "debounce digital inputs" removes very short extra pulses around a real edge, keep it
  on. "hide some trigger errors" hides errors that occur now and then, for example at start and stop
  [help: settings-advanced_filters_error_codes].
- Pulse filter (MTune 1.137, Advanced > Filters/error codes [help: software_releases-1_137]): ignores pulses whose high
  or low time is shorter than the set time in us. A second time applies above a switch-over RPM (MTune
  1.142). Range 0-1000 us, default 40, off [mtune: helpDef.eng.xml, ecuSettingsDefinitions.xml, default.MaxxECU-save].
  RealTime "Pulse Time Trigger" [139] and "Pulse Time Cam" [140] show the real pulse length; "Filter counter trig" [264]
  and "Filter counter home" [265] probably count rejected pulses (by name)
  [mtune: helpDef.eng.xml, ecuRealtimeDataDefinitions.xml]. A 60-2 tooth at 8000 RPM lasts 125 us, so its high time is
  near 60 us: set the filter from the logged pulse time.

## 4. Generic crank trigger systems

The full list has about 95 crank decoders and 80 home decoders [help: trigger_system]. Engine-specific ones are in
[engines.md](engines.md). The generic ones:

| Trigger system | Use it when | Notes |
| --- | --- | --- |
| Missingtooth | Any N-M crank wheel. With or without home | 2-180 teeth, 1-4 missing. By default a tooth more than 50% longer than the previous one is the gap. GM calls 60-2 "58x" [help: trigger_system-missing_tooth] |
| Missingtooth, High Compression | Missing tooth wheel on a high-compression engine with a weak starter | Gap threshold from the average of the teeth before and after the gap, not only the one before. MTune 1.160 [help: trigger_system-missingtooth_high_compression, software_releases-1_160] |
| Missingtooth on cam | N-M wheel on the cam, wired to TRIGGER | Sequential fuel and COP possible; example 8-2 with Home "Not used" and Teethcount 8 [help: trigger_system-missing_tooth_on_cam] |
| Multitooth + Home | Even crank teeth plus a cam pulse (2JZ non-VVTi; Porsche 944 128-131 teeth) | Home edge must fall between two crank teeth (section 5) [help: trigger_system-multitooth_plus_home] |
| Distributor | One pulse per ignition event, cam or crank | Section 7 [help: trigger_system-distributor] |
| Single pulse per 360 degrees | One crank pulse per turn, no cam (example: Honda Dax) | Set 2 cylinders, wasted spark, 360 sequential fuel [help: trigger_system-single_pulse_per_360_degrees] |
| Single pulse per 720 degrees (piggyback trigger) | Piggyback, RPM from an injector or coil signal once per cycle | TRIGGER input. Fuel only [help: trigger_system-single_pulse_piggybacktrigger] |
| Alternating Trig/Home | Two crank sensors, pulses alternate 180 degrees apart | Both sensors needed [help: trigger_system-alternating_trig_home] |

Missing-tooth variants under Advanced trigger options [help: settings-inputs-triggers]:
- "1.5 missing tooth (Renault Megane 3 RS)": gap looks 1.5 teeth long. Set missing teeth to 2; the detector then accepts
  1-3 missing.
- "Bipolar missing teeth": the gap gives an undefined zero crossing (some Renault 60-2). The logger shows two gaps whose
  size changes with RPM. Wrong polarity on a normal wheel gives the same picture, so fix polarity first
  [help: trigger_system-bipolar_missing_teeth].

Wheel: concentric within 0.1 mm, steel, not on the damper, rigid bracket. Keep factory triggers, except Nissan CAS and
Mitsubishi 4/2 at high power [help: solutions_and_faq-trigger_problems].

## 5. Home/cam modes and cam sync for sequential

**Generic home signals** [help: settings-inputs-triggers]:

| Home signal | Use it when |
| --- | --- |
| Not used / none | Wasted spark and non-sequential fuel only |
| On Cam (1 pulse per cam rev.) | One tooth or window per cam turn |
| N-1 on cam | Missing tooth cam wheel (4-1, 8-1). At least 12-1 recommended |
| N-1 on cam (alt trigger point) | N-1 cam with 5+ teeth whose gap overlaps the crank gap |
| N-1 on cam (alt trigger point 2) | Few-tooth N-1 cam overlapping the crank gap, or very high compression where plain N-1 fails |
| N+1 extra tooth, on cam | Even cam teeth plus one extra |
| Crankshaft Deceleration, MAP sensor as sync on ITB / V-twin | No cam sensor (section 6) |

**Cam signal position**: "Before TDC cylinder 1" or "After TDC cylinder 1". If a sequential engine fires 360 degrees
out, flip it. Flipping equals adding 360 to First tooth angle
[help: settings-inputs-triggers, solutions_and_faq-troubleshooting].

**Multitooth + Home placement**: RealTime Data "Home position" shows where the home edge sits between two crank teeth:
50% is midway, 10-90% works, 20-80% is ideal. Outside that, flip HOME polarity
[help: trigger_system-multitooth_plus_home]. A home edge near a crank edge flips between teeth with cam drive slack (the
CBR1000RR page says this explicitly) [help: trigger_system-honda_cbr1000rr].

**Sequential needs a cam.** Sequential injection with crank only sets error 21 and blocks that output type, so the
engine never starts [help: information-error_codes-21]. Fuel method "Sequential 720 without sync" ignores the cam;
injection can then be 360 degrees off, decided at each start [help: settings-fuel-fuel_inj_general].

**Unsynchronized start** (missing tooth crank only) [help: settings-inputs-triggers]:
- disabled: waits for cam sync before firing coils.
- enabled, stops if cam is missing: starts in wasted spark and 360 fuel, switches to sequential when the cam is seen; no
  cam within 6 s stops the engine and sets error 39.
- enabled, keeps running if cam is missing: same, but keeps running in wasted spark and 360 fuel; under load a 720 tune
  can destroy the engine. No knock control or VVT without the cam [help: information-error_codes-39]. That page also
  says running on without a cam is not allowed: it contradicts this option.
- Requires: missing tooth crank, any cam pattern, even cylinder count, 720 fuel, COP. Prove a sequential start first.
  Not with MAP sync or crank deceleration [help: settings-inputs-triggers, trigger_system-crankshaft_deceleration].

**Missing-gap gating** (advanced): the gap detector only works between "min window count" and "max window count" crank
teeth after the cam edge. Count teeth after the cam edge on the scope and leave a few teeth margin
[help: settings-inputs-triggers].

## 6. Sync without a cam sensor: MAP sync and crank deceleration

**MAP sync** (HOME sensor type = MAP-sensor, Home signal = MAP sensor as sync on ITB or V-twin). The vendor calls it not
recommended [help: trigger_system-map_sensor_as_sync_on_itb]:
- ITB: MAP line between throttle blade and intake valve of one cylinder, no balance bridge. V-twin: plenum, cylinder 1
  found from the odd-fire pattern
  [help: trigger_system-map_sensor_as_sync_on_itb, trigger_system-map_sensor_as_sync_on_vtwin].
- Throttle closed while cranking. Used only at start; it cannot resync while running.
- Map dip threshold: pressure drop below ambient that counts as a home pulse, in kPa. The event is the rising edge of
  MAP, normally clear of the crank gap. Set it from an internal ECU log at 500 Hz or faster
  [help: settings-inputs-triggers]. Range 8-80 kPa [mtune: ecuSettingsDefinitions.xml]; MAP-sync base maps use 8-50
  [maps: MAP Home Sensor Threshold]. The help's example sentence with 55, 45 and 35 kPa is garbled.
- Crank systems with MAP sync: Missing tooth, Renix 44-2-2 (both), Mini Cooper SPI MK3, Yamaha YZF 750R, Honda KTM/CRF
  450, Yamaha V-max, VW TDI 60-2-2, Mitsubishi EVO X [help: settings-inputs-triggers]. The ITB and V-twin pages list
  only four of these.

**Crankshaft Deceleration** (Home signal) finds the compression slowdown during cranking on some odd-fire and
single-cylinder 4-strokes. Correctly set, it runs fully sequential from a missing-tooth crank alone. Settings (MTune
1.144, [mtune: ecuSettingsDefinitions.xml]) per [help: trigger_system-crankshaft_deceleration]:
- Tooth offset 1: centre of the compression of the cylinder nearest the gap, in teeth before the gap (negative).
- Tooth offset 2: roughly where the compression slowdown starts, in teeth before the gap.
- min difference: how much longer, in %, the offset 1 tooth must be than the offset 2 tooth.
- Vendor example, Ducati 696: -8, -12, 50%. Read the offsets from the trigger logger: click a bar to make it the zero
  reference, then hover to see the others relative to it.

## 7. Rotary, distributor and odd cylinder counts

**Rotary**: Configuration > Engine settings, Engine type Wankel/rotary. Injection "Sequential 360
(2-stroke/wankel/rotary)" with staged injection; ignition type set for leading/trailing, for example "Wankel wasted
spark leading, sequential trailing"; then tune the trailing table
[help: wirings-engine_specifics-wankel, settings-ignition-ignition_settings]. Fire angle calculation must be Automatic:
manual/oddfire does not work for wankel [help: settings-ignition-ignition_settings]. The vendor RX7 map uses Multitooth
+ Home with 12 teeth per eccentric shaft turn, VR on both inputs, 2 cylinders, First tooth angle 0
[maps: Trigger Wheeltype, Trigger Toothcount, Engine Cylcount]. The RX8 has its own decoder (36-2-2-2)
[help: settings-inputs-triggers, trigger_system-mazda_rx8].

**Distributor** [help: trigger_system-distributor]: one pulse per ignition event, wheel fixed to cam or crank with no
mechanical advance. V8: 8 teeth in the distributor or 4 on the crank; 4-cylinder: 4 or 2. One IGN output only,
Simultaneous injection only, no wasted spark or COP.

**Odd cylinder counts**: the V1 handbook says a home sensor is always needed on odd counts such as 5 or 10
[pdf: v1 p22]. Wasted spark on a 5-cylinder sets error 22, which stops fuel and ignition
[help: information-error_codes-22]. On odd-cylinder missing-tooth engines, compression can make the two gaps per cycle
differ; "ignore second missing gap" skips the gap 360 degrees after the first, and "Adaptive cranking tolerances, odd
cylinder count" looks at 720 degrees [help: settings-inputs-triggers].

## 8. First tooth angle, its sign, and the timing light

- "First tooth angle" (Trigger angle section) is the "sensor position from TDC", with no sign given
  [help: settings-inputs-triggers] [mtune: helpDef.eng.xml]. The V1 handbook: degrees **before** TDC of cylinder 1 at
  which the reference pulse (first tooth after the gap) arrives [pdf: v1 p22]. 0-720, 0.1 step
  [mtune: ecuSettingsDefinitions.xml]; base maps hold 0 to 712 [maps: Trigger Firsttoothangle].
- First estimate: cylinder 1 at TDC, turn the engine backwards until the gap has just passed the sensor, and read how
  far you turned [pdf: v1 p22].
- The value and Cam signal position trade 360 degrees: 6G72 697 with Before TDC, 337 with After
  [help: trigger_system-mitsubitshi_6g72]. The 2JZ maps agree: 367 with Before, 7 with After [maps: Trigger Cam Window].

**Procedure with a timing light**:
1. Get stable RPM and In Sync = 1 while cranking [help: settings-inputs-triggers].
2. Tick "Lock ignition angle", set "Ignition lock angle", for example 10 BTDC [help: settings-ignition-ignition_settings].
3. Clamp the light on the lead of the first cylinder in the firing order [pdf: v1 p23].
4. Change First tooth angle until the mark reads the lock angle (direction: below).
5. Raise RPM. If the mark drifts, adjust "Ignition system delay" (Ignition > Ignition settings, default 40) until it
   holds [help: settings-ignition-ignition_settings]. The help gives no unit; µs is likely [assumed]. A longer delay
   should fire earlier, so raise it if the mark retards with RPM [assumed].
6. Untick the lock.

**Which way to move it: not settled by the sources.** No help page, tooltip (English or Swedish), V1 handbook,
quickguide or screenshot states it, and no help page gives an OEM gap position to check a base map against. From the
V1 "before TDC" definition alone, +1 deg on First tooth angle retards the real spark by 1 deg, so a light showing more
advance than the lock means raise the value by the difference [assumed]. The test that settles it: with the lock at 10 BTDC, raise First tooth angle by 5 and
watch the mark. It moves 5 deg toward retard: the rule holds. It advances 5: invert it. Any other amount: the light
or the lock is wrong, not the offset.

- A light cannot see a 360-degree phase error: cylinder 1's coil fires at the same crank position on either turn.
  Sputtering with correct light timing points at Cam signal position, firing order or output order
  [help: solutions_and_faq-troubleshooting].
- Re-set First tooth angle after switching between the old and new MX5 NB decoders
  [help: trigger_system-mazda_mx5_99_05].

## 9. Trigger oscilloscope

Diagnostics > Trigger oscilloscope shows the voltage on the physical TRIGGER and HOME pins only. A digital input used as
home through an input function shows nothing on HOME [help: settings-diagnostics-trigger_oscilloscope].

- Use it for: input voltages, VR arm levels, VR polarity, missing zero crossings, and the crank/cam relation on
  Multitooth + Home. Not for reading the wheel pattern: use the logger
  [help: settings-diagnostics-trigger_oscilloscope].
- Start mode Continuous or Single; start on Direct, home signal, trigger error, or Cylinder TDC of a chosen cylinder
  [help: settings-diagnostics-trigger_oscilloscope].
- Sample time: start low and raise it. When cranking, start at 200 ms (about one turn); go lower for wheels with many
  teeth. Trigger marks that do not sit on the waveform, or a squashed waveform, mean the sample time is too long and the
  picture is useless [help: settings-diagnostics-trigger_oscilloscope].
- Reading it: the dots are where the ECU triggers. The digital home must rise above the dotted arming line and fall to
  about 0 V. More pulses on CAM than on crank means the two inputs are swapped
  [help: solutions_and_faq-trigger_problems].
- A VR trace that spikes and lacks zero crossings (sensor saturating at the gap) gives trigger errors. Fix: about 3 kOhm
  in series between sensor and ECU input [help: solutions_and_faq-trigger_problems].

## 10. Trigger logger and live channels

Diagnostics > Trigger logger plots the time in microseconds between edges on one input
[help: settings-diagnostics-trigger_logger]. It ignores the decoder settings; only the input sections (type, polarity,
arming) matter. Set those first, with the scope [help: solutions_and_faq-trigger_problems].

- Settings: enable, sample count (nothing shows until that many edges arrived), logging mode = TRIGGER, HOME/CAM or any
  DIN. It logs only the selected input [help: settings-diagnostics-trigger_logger].
- Hover over a paused chart for tooth number and time. SHIFT+click sets a reference tooth for counting. "%" is the
  length relative to the previous gap: 301% means 2 missing teeth, because the gap is the normal interval plus two
  [help: settings-diagnostics-trigger_logger].
- Colours: green/blue fine, orange (yellow on the logger page) a problem; green does not prove a clean signal
  [help: solutions_and_faq-trigger_problems, settings-diagnostics-trigger_logger].
- A blank gap in the plot is USB bandwidth at high RPM, not a trigger fault; any number of teeth may be missing there
  [help: settings-diagnostics-trigger_logger].
- Decode a wheel: count short bars and long bars. Example: 3 short, 1 long at about 3x gives 3 + 1 + 2 missing = 6-2
  [help: settings-diagnostics-trigger_logger].
- Good 60-2: 57 short bars and 1 bar about three times longer. Cranking always varies more; a slow wave with compression
  is normal [help: settings-diagnostics-trigger_logger].
- Random long bars: arming too high, teeth dropped. Tooth after the gap a bit long: probably wrong polarity
  [help: settings-diagnostics-trigger_logger].

**Live channels** (Live-logger > Select channels > Trigger) [help: solutions_and_faq-trigger_problems]. IDs and units
[mtune: ecuRealtimeDataDefinitions.xml]; none has a value lookup:

| Channel [ID] | Read it as |
| --- | --- |
| In Sync [38] | must be 1 while cranking and running |
| Trigger counter [36], Home counter [37] | must climb while cranking (home only with a home sensor) |
| Lost sync count [39], Last sync error [40], Revs since sync [1247] | Lost sync count rises on repeated faults [pdf: v1 p22] |
| Home position [50], % | Multitooth + Home: 20-80% ideal |
| Trig Voltage Max/Min [82]/[83], Trig Arm Voltage [405], Home ... [84]/[85]/[406], V | peak and arm level now |
| Lasttooth ticks [41] us, Lasttooth angle [42], Lasttooth corr [751] us/deg | corr should be steady; if not, the wheel does not match the settings [help: advanced-realtime_data] |
| Cnt at sync loss [120], Tick at sync loss 0-6, Cam at sync loss 0-5 | tooth times and cam times captured at the last sync loss |
| Sync without cam [497], Adaptive level [505] %, Short trigger cntr [209] | unsynchronized start and advanced-tolerance state (names only) |
| Trigger Duty [561], Home Duty [811], % | signal duty |

Most are in groups "Trigger", "Trigger/Pulse inputs" and "Trigger Debug". The public sample log has none [log].

## 11. Capturing an unsupported pattern

Crank, home and VVT alike [help: solutions_and_faq-capture_trigger_signals]: compare with the example loggers on the
trigger pages; set sensor type, polarity and arming with the scope; otherwise send the vendor a logger capture of the
whole pattern and a photo of the wheel (their example looked like 6-2 but was 18-2-2-2).

## 12. Noise and interference

- Error 19 (EMI) logs when interference is too high to handle (since MTune 1.70). The vendor finds non-resistor plugs
  behind about 90% of trigger interference cases. A resistor plug has over 500 Ohm between terminal and electrode
  [help: information-error_codes-19].
- Also: low-resistance leads, a trigger sensor inside a distributor next to a strong ignition, grounding faults, sensor
  ground tied to engine ground [help: information-error_codes-19].
- Very high noise also disturbs the internal MAP sensor; "Disable EMI warning" only hides it
  [help: information-error_codes-19].

## 13. Trigger error codes

| Code | Name | Meaning and first check |
| --- | --- | --- |
| 21 | Invalid fuel/ignition-mode with current trigger-system | Sequential with no home; blocks the wrong output type [help: information-error_codes-21] |
| 22 | Invalid cylinder count with current fuel/ignition-mode | For example wasted spark on 5 cylinders; stops fuel and ignition [help: information-error_codes-22] |
| 32 | Trigger error: Timeout | Not a fault: signals stopped, engine stopped [help: information-error_codes-32] |
| 33 | Too few trigger-teeth before sync signal | Help gives no text. A gap or sync seen early: compression stretching a tooth, dropped teeth, or teeth count set too high [assumed] |
| 34 | Too many trigger-teeth before sync signal | Help gives no text. Noise edges, gap not recognised, or teeth count set too low [assumed] |
| 35 | Trigger signal too early | Help gives no text. Extra edge (noise) or wheel runout [assumed] |
| 36 | Trigger signal too late | Help gives no text. Dropped tooth (arming too high) or heavy compression slowdown [assumed] |
| 37 | Trigger/Cam Pattern Error | Expected pattern not seen: wrong decoder settings, damaged wheel, or unsupported pattern [help: information-error_codes-37] |
| 38 | Trigger/CAM pattern expected error | Same text as 37 [help: information-error_codes-38] |
| 39 | No cam signal / incorrect pattern | No cam in 6 s (3 s before 1.144) [help: software_releases-1_144, information-error_codes-39] |

## 14. How the tune stores it

Names checked in the 166 base maps with a trigger section. Limits and versions from [mtune: ecuSettingsDefinitions.xml],
defaults from [mtune: default.MaxxECU-save]. Option numbers are inferred from base maps of known engines: confirm in
MTune. Declared maxima of option settings (Wheeltype 2, input types 1) are below values in use and do not bound them.

| Tune name | MTune setting | Values and meaning |
| --- | --- | --- |
| `Trigger Input Type` | Trig sensor type | 0 Digital, 1 VR zero-crossing (inferred: hall M54, LS, VQ35 = 0; VR 2JZ, M50 = 1). Default 1. 10 in two maps, unknown |
| `Home Input Type` | HOME sensor type | 0 Digital, 1 VR, 2 Not used, 3 MAP-sensor, 4 On digital input (inferred: no-cam maps, Ducati crank decel = 2; ZX14, KTM 450, Harley MAP sync = 3; N62 = 4). Default 2 |
| `Trigger Polarity`, `Home Polarity` | polarity | 1 Rising, 0 Falling (inferred: Mercury BBC and Pajero 4A30T pages say rising, maps hold 1). Default 0 |
| `Trig voltage RPMPt`, `Trig voltage TrigVoltagePt`, `Trig voltage HomeVoltagePt` | arming table | 4 points; 0-18000 RPM, 0.04-9 V. Home default 0.2, 0.4, 3, 3 V |
| `Trigger Trig VoltageMode`, `Trigger Home VoltageMode` | manual or automatic arming (MTune 1.99) | default 0; 0 = Manual table likely, unconfirmed |
| `Trigger Trig CustomDigitalLevels Enable`, `... Rising`, `... Falling` (also Home) | threshold voltages (1.122) | 0-10 V; stored 3 / 2 V, the help says 3.5 / 2.0 |
| `Trigger Wheeltype` | Trigger system | default 1; see below |
| `Trigger Missing tooth Camsync` | Home signal (missing tooth) | default 0; see below |
| `Trigger multitooth Camsync` | Home signal (Multitooth + Home): home once per crank turn or per cam turn [mtune: helpDef.eng.xml] | 1 per cam turn, On Cam (2JZ); 0 per crank turn (Audi S2 and M30 flywheel sensors, RX7) (inferred); 112 S2000 F20C, 117 6G72 |
| `Trigger Cam Window` | Cam signal position (1.56) | 0 Before TDC cylinder 1, 1 After (inferred, strong: 6G72 page and map, 2JZ maps) |
| `Trigger Toothcount`, `Trigger Missingtoothcount` | teeth count, missing teeth | 1-180 and 1-6 (help: 2-180, 1-4). Multitooth + Home: teeth per crank turn; a wheel on the cam counts half [mtune: helpDef.eng.xml]. Default 60-2 |
| `Trigger Firsttoothangle` | First tooth angle | 0-720 deg, 0.1 step, default 90 |
| `Trigger Nissan SyncSize`, `Trigger Nissan Accept CAS Delay` | Sync window size (4-60, RB maps 24, SR20/CA18 16); accept some CAS errors at high RPM (1.40) | |
| `Trigger Audi Special` | Audi cam handling; "Modified Cam-position" for non-stock cam or pulleys [mtune: helpDef.eng.xml] | 0 in all maps |
| `Trigger MissingTooth StartWithoutCam` | unsynchronized start (1.142) | 0 disabled (default); 1 and 2 seen, list order unconfirmed |
| `Trigger Adv Enable`, `Trigger Adv ExtraTolLowRPM` | Advanced trigger options, Trigger time tolerance (1.100) | ExtraTolLowRPM 0, 1, 3, 5, 6 seen, default 3, not mapped |
| `Trigger Adv Crank Tolerance` | Missing tooth tolerance (1.107) | 0-100 %, default 90 |
| `Trigger Adv Missing Tolerance`, `Trigger Adv Missing Tolerance Cranking` | missing tooth threshold running (1.129) / cranking (1.136) | 110-1000 % of the previous tooth; 0 = not set |
| `Trigger Adv Crank Missing Gateing Enable`, `... Min`, `... Max`, `Trigger Adv Crank Missing Ignore Second Gap` | gating, 0-200 teeth; ignore second gap (1.129) | |
| `AdvTrigger CrankAccel RefOffset1`, `AdvTrigger CrankAccel RefOffset2`, `AdvTrigger CrankAccel MinDiff` | Tooth offset 1/2 (-49 to -1), min difference (5-200 %) | default -8, -12, 50 |
| `MAP Home Sensor Threshold` | Map dip threshold (1.119) | 8-80 kPa, 0.1 step |
| `Ignore Some TriggerErrors` | hide some trigger errors (1.116) | default and 156 maps 170, 0 in 9; 170 probably "hide" |
| `Supress EMI Warning`, `DIN Debounce` | Disable EMI warning (1.70), debounce digital inputs | defaults 0 and 1 |
| `Inhibit Fuel`, `Inhibit Ignition` | Disable fuel (1.23), Disable ignition (1.13) | default 0 |
| `Ign Enable Lock Angle`, `Ign Angle Lock` | Lock ignition angle, lock angle -20 to 60 deg | off in all maps |
| `Ign Delay` | Ignition system delay, 0-250, unit not stated (1.23) | default 40 |

**`Trigger Wheeltype`, inferred** [maps: Trigger Wheeltype]. The numbers are fixed IDs, not positions in the
alphabetical list. Strong: 1 Missingtooth (91 maps), 2 Multitooth + Home (2JZ, 1JZ, 1UZ, RX7), 17 Audi 5-cylinder (Audi
S2), 43 Mercury Marine BBC. One map each: 0 Distributor, 27 Mitsubishi EVO X, 35 Chrysler Hemi SRT-8, 38 Mazda 1.6 MX5,
41 Nissan VQ35DE (VQ35 and R35 maps), 65 Mitsubishi 6G72, 73 Rover 620, 86 KTM 450, 106 Mitsubishi Pajero 4A30T, 107 Mercedes M119, 110
Volvo D-jet 123. Groups: 18 and 34 are both on Nissan CAS maps (probably two of the CAS V1-V3 decoders; V3 is the one
the vendor recommends [help: trigger_system-nissan_cas]); 20 on EVO 4-8 maps (likely Mitsubishi 4/2); 22 on the K20Z4
map; 23 on the EJ20 (early) map; 33 and 60 on GM LS maps (likely the two LS 24x variants). 19, 21, 25, 29, 30, 32, 42,
59, 126: too few or mixed maps to name.

**`Trigger Missing tooth Camsync`, inferred** [maps: Trigger Missing tooth Camsync]: 0 none (all wasted-spark/batch
maps), 1 On Cam (1 pulse per cam rev.). Engine-specific IDs from a single engine family: 101 BMW 6+1 extra (S50B32, S54,
S62), 108 2JZ VVT 3-teeth (also on the 1G-FE map), 110 Ford Coyote, 111 Porsche 996 M96/70, 114 Hemi SRT-8, 121 Honda L15A/L13B, 122 Nissan
VQ35DE/VR38DETT, 124 Toyota 1GR-FE, 128 MAP sync V-twin (Harley), 131 MAP sync ITB (ZX14), 144 BMW S65, 152 Ford Barra,
158 BMW N54 family, 159 Ferrari F136, 166 Crankshaft Deceleration (Ducati 696), 173 Jaguar AJ16, 190 Daihatsu Mira
KF-VE. 120 is on three VAG V6/V8 maps, 148 on both Subaru EJ maps. 107, 116, 141 sit on maps of different makes.

## 15. Flaws to look for

- Sequential fuel or COP with `Trigger Missing tooth Camsync` = 0 (no home): error 21, no start.
- `Trigger Toothcount` and `Trigger Missingtoothcount` that do not match the wheel. They count only with Missingtooth
  (`Trigger Wheeltype` 1) and Multitooth: beside another decoder 64 maps just keep the idle default 60-2
  [maps: Trigger Wheeltype]. Never read the wheel from them there.
- First tooth angle copied from another engine and never checked with a light. BMW 60-2 maps hold 84-86 (M20, M30, M50,
  S50, S54) but 324 (M54, M50 VANOS plugin): a value fits one sensor setup only.
- Polarity changed after the angle was set (VR): timing off by a few degrees.
- Arming table above the cranking peak at the low RPM points: teeth dropped while cranking, start fails. Arming so low
  that noise passes: random errors at speed.
- Bipolar sensor type or decoder on a generic wheel, before polarity was checked.
- `Trigger Adv Enable` = 1 without a logger showing why: loose cranking thresholds can accept a false gap.
- Unsynchronized start "keeps running" on an engine with knock control or VVT, or on a tune with 720 fuel and ignition
  that will see load in limp mode.
- `Supress EMI Warning` on, or `Ignore Some TriggerErrors` hiding errors on a car with an unexplained misfire.
- Out-of-range values in unused fields (vendor maps): `Trigger Adv Crank Tolerance` 6553.5 (limit 100), `MAP Home
  Sensor Threshold` -614.4 (limit 8-80) [mtune: ecuSettingsDefinitions.xml]. Wrong once the feature is enabled.
- Lock ignition angle left on (`Ign Enable Lock Angle` = 1): timing table ignored.
- `Ign Delay` far from 40 us without a note of a drift test.
- Distributor decoder with more than one IGN output or non-simultaneous injection.
- Multitooth + Home where the logged Home position sits under 10% or over 90%.

## 16. Fault table

| Symptom | Likely cause | Check |
| --- | --- | --- |
| No RPM while cranking, trigger counter flat | Wrong sensor type, pull-up off on hall, wiring, arming too high | Scope; then live channels |
| RPM shown, In Sync stays 0, home counter flat | Home type, pull-up, polarity, wrong Home signal option, inputs swapped | Scope both inputs; home counter |
| RPM shown, In Sync 0, home counter rising | Cam pattern not matched, home edge on top of the crank gap | Flip home polarity; gating; Home signal choice |
| Syncs, spits and sputters, timing light correct | 360 degrees out | Flip Cam signal position; firing order; output order |
| Timing light wrong by a fixed amount | First tooth angle | Section 8 |
| Timing drifts with RPM | Ignition system delay; VR arming/polarity edge shift; wheel runout | Lock angle and rev it; scope peaks |
| Logger: tooth after the gap too long, or two gaps | Wrong polarity; else bipolar gap wheel | Flip polarity first |
| Sync lost cranking only, small high-compression engine | Compression stretches teeth into a false gap | Missingtooth, High Compression; adaptive tolerances; gating |
| Sync lost at high RPM or load | EMI (plugs, leads, grounds), bracket flex, runout | Error 19; scope with Trigger error start |
| VR trace spikes without zero crossing | Sensor saturating | About 3 kOhm series resistor; wheel gap shape |
| MAP sync never syncs | Throttle opened while cranking, dip threshold wrong, MAP line on a balance tube | 500 Hz internal log of MAP while cranking |
