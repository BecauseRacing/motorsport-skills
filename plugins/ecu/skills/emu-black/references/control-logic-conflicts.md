# EMU Black: control logic, contradictions and open points

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [control-logic.md](control-logic.md); the sections below were moved here unchanged.

## 1. Contradictions in the vendor files

| Topic | Source A | Source B | Note |
| --- | --- | --- | --- |
| Cranking dose | "taken directly from Cranking fuel table" [pdf: guide3 p17], as the V2 and Classic status bar help says for their ms tables [help2: statusBar.html; help1: statusBar.html] | VE-based dose scaled by Cranking fuel [help: Enginestart#Cranking/Crankingfuel1] | Table is "VE scale", offset -100 [def: crankingCorrTbl]; help fits |
| RPM Limit vs rev limiter | Fuel cut RPM below the rev limiter [help: Fueling#Fuelcut] | Rev limiters below RPM Limit [help: Ignition#Revlimiters] | Second fits a full-cut backstop |
| Cut percent texts | Spark cut percent = injector cut, Fuel cut percent = ignition cut [help: Ignition#Revlimiters/logGroup_Revlimiters] | Spark cut percent = ignition events cut [help: MiscElements#log_Ignition] | Swapped in the first |
| Overrun status 10 | "Blocked by DBW CAN control" explained as rev matching [help: Overrun#Overrun] | List text [enum: overrunStatus] | Copy error; 11 Disabled by switch missing in help |
| Launch control | Cut PID, Ignition PID, exit angle and cut settings [help: Sport#Launchctrl_/CutPID, Sport#Launchctrl_/IgnitionPID, Sport#Launchctrl_/Strategyexit] | `lcCutKP`, `lcIgnKP`, `lcExitIgnAngle` last in 3_056; absent from 3_057 on [client: XML/Project/version3_056.xml] | Help describes settings removed in 3.057 |
| Other help-only settings | Rolling start PID and limits (`ralP`, `ralMaxSC`) [help: Sport#Rollingstart]; EWG PID [help: Boost#EWG/Parameters]; `shortTermDisableDuringAccEnrch` [help: Fueling#Shorttermtrim/Parameters]; `customNitrousCorrectionModify` [help: Fueling#Corrections/General] | Not in 3.061 [client: XML/Project/version3_061.xml] | Last present 3_022, 3_029, 3_026, 3_045 [client: XML/Project/version3_045.xml] |
| Channel names | "I.Soft Rev Limiter Correction" [help: Ignition#Corrections]; "Idle air %" as `idleDC` [help: Idle#logGroup_Idle]; "ALS Active" `alsActive` [help: Sport#ALS/logGroup_ALS] | "I.Rev limiter correction", `idleAirflow`, no `alsActive` [logdef: ignSRLCorr, idleAirflow] | Renamed or removed channels |
| Rev limiter target source | List ends at Fuel pressure prot.; "Function", "Ethanol" [help: Ignition#Revlimiters/logGroup_Revlimiters] | Adds Launch control 9, Rolling start 10; "User function", "Ethanol content" [enum: revLimiterSource] | Use the list |
| VVT status | No value 6 [help: Functions#Fn1] | 6 Active - Target override [enum: vvtStatus] | Help list older |
| Log rates | 25, 50, 100 or 200 Hz [pdf: guide3 p47] | Analog 4 at 250 Hz [pdf: migration p5] [help: Sensorsandinputs#Analoginputs] | `logFreqMult` 10 [logdef: analogIn4] |
| Function rate | 25 Hz, "same as the log channels" [help: Functions#Functions] | Several log rates (row above) | 25 Hz is the base log rate |
| Timer length | Max 12.5 s [help: Timers#Timers] | Timer channels ubyte /10 s (to 25.5) [logdef: timer1] | Channel range wider than the stated limit |

## 2. What the sources do not settle

| Question | Test that settles it |
| --- | --- |
| V3 fuel equation: corrections multiplied or added | Steady cell, log Injectors PW with one correction active, then two; compare ratios |
| Whether Injectors PW includes dead time | Change Injectors cal. by a known amount at idle; watch Injectors PW move by that amount or not |
| How a % correction acts on the lambda target ("modify" = Lambda target) | Custom corr. 1 at +10 % Always active; compare Lambda target with Lambda target from table |
| Sum and order of ignition adders, priority of replacing angles | Log Ignition Angle, Ignition From Table and every correction value; compare the difference with their sum; enable two replacing strategies at once |
| Which switch state selects table 2 | Toggle the switch with the engine off; read VE table index |
| On/off voltage of an analog user switch | Sweep the input voltage; log the user switch |
| Short term trim scaling: raw / 16 - 1600 or (raw - 1600) / 16 | A V3 log with trim active; the reading that stays inside -100..100 % and moves with Lambda / Lambda target is right |
| Lambda error mult. scaling ([assumed]; V3 has two readings, V2 is supported by the samples: [control-logic.md](control-logic.md) section 10) | Compare the channel with Lambda / Lambda target in a steady log |
| Fuel and spark in DELAYED TURN OFF | Log ECU State, Injectors PW and dwell after key-off with Delayed turn off on |
| Whether Pit limiter ranks in the DBW priority | Pit limiter with Override DBW active together with another source; read DBW Target source |
| Loop rates of fuel, ignition, idle, boost, DBW | Not testable from logs at 25 to 250 Hz; ask the vendor |
