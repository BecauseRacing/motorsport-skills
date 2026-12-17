# MaxxECU: nitrous

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Menu, enable and limits
- 2. Fuel: wet, dry, NFR
- 3. Ignition retard
- 4. Stage type, conditions, spool, timer
- 5. Protection
- 6. Log channels and table axes
- 7. Flaws to look for

Launch, traction and power management, which cut and so switch nitrous off, are in
[motorsport.md](motorsport.md). Tune names are for stage 1; stages 2 to 6 repeat them with the stage number.

## 1. Menu, enable and limits

Menu Nitrous: General, Protection, Timer, Stage 1 to 6 [help: settings-nitrous, settings-nitrous-general,
settings-nitrous-protection, settings-nitrous-timer, settings-nitrous-stages]. Six stages since 1.109; that
release asks to re-check every nitrous setting after the update [help: software_releases-1_109].

- Overall enable (`N2O Enable`, default 0 = off): always active, or by the digital input Nitrous enable switch.
  A stage output turns on only when all its conditions and every enabled safety hold [help: settings-nitrous-general].
- Max RPM (`N2O Power Max RPM`): all stages off at this RPM. Range 1000 to 18000, default 7200
  [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]. The 1.118 change "nitrous RPM can be 0 for
  testing" can only be the stage min RPM (`N2O Power Min RPM Stage 1`, range 0 to 18000): max RPM cannot go
  under 1000 [help: software_releases-1_118][mtune: ecuSettingsDefinitions.xml].
- Max MAP (`N2O Power Max MAP`, 70 to 2000 kPa abs, default 400) exists in the definitions; no help page or
  tooltip describes it [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save].
- Purge solenoid output and Nitrous purge digital input since 1.123 [help: software_releases-1_123].

## 2. Fuel: wet, dry, NFR

Stage fuel mode (`N2O Stage 1 Fuel Mode`): wet, the ECU adds no fuel; dry, the ECU adds fuel computed from the
nitrous flow [help: settings-nitrous-stages]. Default 1 and 1 in 164 maps; that 1 means dry is inferred from
the option order [mtune: default.MaxxECU-save][maps: N2O Stage 1 Fuel Mode].

Nitrous flow (`N2O JetMode Stage 1`): from jet size (`N2O Stage 1 Jet Size`, 10 to 150, default 50) and jet
count (`N2O Stage 1 Jet Count`, 1 to 12) through a built-in table of theoretical jet flow, or from a manual flow
value (`N2O ManFlow Stage 1`). Jet mode ignores solenoid, line and valve restriction; for big systems the
tooltip says to measure the real flow and enter it [mtune: helpDef.eng.xml, ecuSettingsDefinitions.xml].

Fuel constant mode (`N2O NFR Mode`, default 0, since 1.124) [help: settings-nitrous-general][mtune: ecuSettingsDefinitions.xml]:
- Default: NFR 5.6, gasoline equivalent. Deliberately rich.
- User NFR, gasoline equivalent (`N2O Manual NFR`, 1 to 20, default 7): the ECU corrects for the selected fuel,
  so one NFR works for every fuel.
- User NFR, no fuel type correction: you enter the real ratio for your fuel; methanol needs lower numbers.

NFR is nitrous mass per fuel mass, so the added fuel is nitrous flow divided by NFR [assumed]. A lower NFR
adds more fuel. Stoichiometric N2O to gasoline is about 9.7 by mass, to methanol about 4.1 (from the
reaction equations), so 5.6 on gasoline is well rich of stoich [assumed]. `N2O Manual NFR` = 7 in the maps
does nothing in default mode.

Fuel correction (`N2O Fuel Correction`, -100 to 500 %, default 0): richer or leaner than the computed dry
fuel. Shown only in default NFR mode [help: settings-nitrous-general][mtune: ecuSettingsDefinitions.xml].
Five maps hold 2560, an unset value [maps: N2O Fuel Correction].

Per stage fuel correction (`N2O Stage 1 Enable FlowCorr`): default (fuel constant) or a table
(`N2O Stage 1 FlowCorr`, % of the main VE against solenoid duty, 0 to 1000; 100 to 150 against channel 518 in
165 maps) for non-linear delivery [help: settings-nitrous-stages][maps: N2O Stage 1 FlowCorr].
Target lambda per stage (`N2O Stage 1 Use LambdaTable`, `N2O Stage 1 Lambda Table`, 0.3 to 2.4; 0.8 in the
maps) since 1.140 [help: software_releases-1_140][maps: N2O Stage 1 Lambda Table].

Off delays [help: settings-nitrous-general][mtune: helpDef.eng.xml, default.MaxxECU-save]:
- Fuel off delay (`N2O Off Delay`, 0 to 5 s, default 0.1): fuel keeps flowing after the solenoid closes, while
  nitrous left in lines and manifold burns.
- Retard off delay (`N2O Ign Off Delay`, 0 to 5 s, default 0.2): the same for the retard.
- The help suggests 0.2 s for both on a mild system; the fuel default is only 0.1.

## 3. Ignition retard

`N2O Stage 1 RetardTable`: retard stored POSITIVE, 0 to 50 degrees; default flat 3, 3 in 160 maps
[mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save][maps: N2O Stage 1 RetardTable]. A negative value
cannot be entered, so the table never adds timing. Applied while the stage is active and for the retard off delay.

PWM stages: the retard is scaled by duty; 4 degrees at 50 % duty gives 2 [help: settings-nitrous-stages].
Contradiction: the help calls this automatic, but 1.148 fixed an option named "Interpolate retard based on
solenoid duty", and `N2O Stage 1 Ign Retard Mode` (0 in all maps) exists [help: software_releases-1_148]
[maps: N2O Stage 1 Ign Retard Mode]. Check Nitrous correction [275] in a log at part duty.

Several active stages: whether their retards add up is not stated. Read channel 275 [assumed].

## 4. Stage type, conditions, spool, timer

[help: settings-nitrous-stages, settings-nitrous-timer][mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]
- Stage type (`N2O Stage 1 PWM Mode`): on/off or PWM. PWM frequency 10 to 200 Hz, default 20. Opening duty
  (`N2O Stage 1 Min Duty`, 0 to 80 %): the duty where the solenoid starts to flow; re-set it whenever the
  frequency changes. Duty table `N2O Stage 1 PWMTable` (against the nitrous timer [517] in 161 maps). PWM
  solenoids need external drivers.
- Extra adjustment table (`N2O Stage 1 Extra Table`, -100 to 100 %, 1.122), against Power Adder Adjustment [800]
  in 156 maps, disabled by default: this is where power management's power adder reaches nitrous
  [maps: N2O Stage 1 Extra Table]. 1.140 fixed a negative extra value larger than the main duty
  [help: software_releases-1_140].
- Solenoid test (1.121): test duty and time. Remove the nozzles or let the manifold clear first; nitrous left in
  the intake can backfire.
- Activation: conditions, or conditions plus the stage input. Conditions (defaults): min TPS 90 % (20 to 100),
  min RPM 3800, min MAP 90 kPa abs, min gear 0, min speed 0, min nitrous timer 0 s (0 ignores the timer).
- Spool mode: active during launch control, for big turbos; min and max RPM (3000, 4000), TPS (90, 100 %) and
  MAP (90, 250 kPa). `N2O SpoolRPMFromLaunchCtrl Stage 1` and `N2O Spool Max From Launch Adjust Stage 1`
  (-2000 to 2000, 1.114) suggest the spool RPM can follow the launch RPM plus an offset (inferred from the names).
- Timer (`N2O Timer Mode`): after the chosen input is released, the Nitrous timer counts in 1 ms up to 30 s.
  Hold below TPS (`N2O Timer Hold TPS`, default 50 %) freezes it so a pedal-back does not delay later stages.
  Digital inputs Nitrous timer run (1.146) and Time after launch/N2O timer hold (1.161)
  [help: software_releases-1_146, software_releases-1_161].

## 5. Protection

[help: settings-nitrous-protection][mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]
- Min CLT (`N2O Min CLT`, default 70 degC).
- Disable at rev limit (`N2O Safety RPM Limit disable`, default 1 = active): nitrous off before the limiter.
- Disable at fuel or ignition cuts (`N2O Safety Cut disable`, default 1 = active): any cut, including traction
  control and power management, closes the solenoids. The help says drag tuners may turn it off. 0 in 5 maps.
- Safety reactivation delay (`N2O React Delay`, 0 to 10 s, default 1).
- EGT protection (`N2O EgtProt Enable`, max `N2O EgtProt Temp` 0 to 1200 degC, default 1000; delay 1 s): uses EGT highest.
- Lambda protection (`N2O LambdaProt Enable`, max lambda 0.5 to 2.5, default 0.9; delay 0 to 10 s, default 1).
  Both protections are off by default and in nearly every map [maps: N2O EgtProt Enable, N2O LambdaProt Enable].
- 1.122 fixed lambda protection acting before the system was active; 1.142 fixed protection at 0 % PWM duty
  [help: software_releases-1_122, software_releases-1_142].

## 6. Log channels and table axes

[mtune: ecuRealtimeDataDefinitions.xml]

| ID | Channel | Note |
| --- | --- | --- |
| 517 | Nitrous Timer | s, 0 to 30 |
| 518 to 523 | Nitrous Stage 1 to 6 Duty | % |
| 544 to 549 | Nitrous Stage 1 to 6 Active | |
| 538 to 543 | Nitrous Stage 1 to 6 Active Time | s |
| 275 | Nitrous correction | ignition, degrees, -60 to 60 |
| 789 | Nitrous Protection | bits: 1 general, 2 EGT, 4 lambda (1.122) |
| 927 | Nitrous Enabled | 0 disabled, 1 conditions not met, 2 conditions met (1.146) |
| 808, 809, 810 | Nitrous Fuel Flow, Nitrous Flow (lb/hr), NFR | check that 808 is about 809 divided by 810 |
| 274 | Nitrous Est HP | |
| 800 | Power Adder Adjustment | from power management |

Retard reason [590] bit 512 = Nitrous [mtune: ecuRealtimeDataDefinitions.xml].

## 7. Flaws to look for

- Safeties off: `N2O Safety RPM Limit disable` or `N2O Safety Cut disable` at 0 with no EGT or lambda protection.
- Unset values read as real ones: jet size 65535, jet count 255, max RPM 65535, timer 65.535, fuel correction 2560
  [maps: N2O Stage 1 Jet Size, N2O Power Max RPM].
- Dry stage with jet mode on a large system whose real flow was never measured.
- Manual NFR edited while NFR mode is still default (no effect), or a methanol NFR entered in a gasoline-equivalent mode.
- PWM stage with opening duty left from another frequency.
- Fuel off delay shorter than the retard off delay with long lines.
- Retard table at the 3 degree default for a big shot, or retard expected from a negative number (not possible).
- Power adder wired into the extra table but the extra table left disabled.
