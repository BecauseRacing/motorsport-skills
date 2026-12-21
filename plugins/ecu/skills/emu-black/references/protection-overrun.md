# EMU Black: protection, overrun (deceleration fuel cut, pops and bangs)

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [protection.md](protection.md); the sections below were moved here unchanged.

## 1. Overrun (deceleration fuel cut, pops and bangs)

Menu Overrun [menu: Overrun], new in V3 [pdf: migration p11]. Two table sets (index 1 and 2), switched by Tables
switching / Switch Overrun tables `tblsOverrun` [help: Overrun#Overrun; def: tblsOverrun].

Parameters [menu: Overrun/Parameters]:

| Display name | Variable | Unit, range (shown) | Default | Base map |
| --- | --- | --- | --- | --- |
| Enable | `overrunEnable` | bool | 0 | 1 |
| Active when PPS below | `overrunPPSOn` | %, 0 to 100 (divider 10) | 2.0 | 2.0 |
| Inactive when PPS above | `overrunPPSOff` | %, 0 to 100 (divider 10) | 3.0 | 3.0 |
| Active when RPM above | `overrunRPMActive` | RPM, 600 to 10000 | 2200 | 2500 |
| Inactive when RPM below | `overrunRPMInactive` | RPM, 600 to 10000 | 2000 | 1800 |
| Ignition enter rate | `overrunIgnEnterRate` | °/cycle, 0.5 to 50 (divider 2) | 4 | 50 |
| Ignition exit rate | `overrunIgnExitRate` | °/cycle, 0.5 to 50 (divider 2) | 4 | 2 |
| Exit fuel enrichment (trailing space) | `overrunExitEnrich` | %, 0 to 250 | 30 | 30 |
| Exit fuel enrich. decay rate | `overrunExitDecayRate` | %/cycle, 1 to 100 | 20 | 10 |
| Override DBW | `overrunDBWOverride` | bool | 0 | 0 |
| Disable switch | `overrunDisableSwitch` | switch list | 0 = None | None |

[def: overrunEnable, overrunPPSOn, overrunPPSOff, overrunRPMActive, overrunRPMInactive, overrunIgnEnterRate,
overrunIgnExitRate, overrunExitEnrich, overrunExitDecayRate, overrunDBWOverride, overrunDisableSwitch;
maps: AUDIA3_R32_BUB_FW_3_057_V1]

Tables, 8 cells each, X axis `overrunRPMBins` (Engine RPM, default 1000 to 8000 in 1000 steps; base map 1000 to 6000):

| Table (set 1 / set 2) | Variable | Unit, range | Default | Base map set 1 |
| --- | --- | --- | --- | --- |
| Ignition angle 1 / 2 | `overrunIgnition` / `overrunIgnition2` | °BTDC, -30 to 30 (divider 2) | 0 | 7 in every cell |
| Fuel corr. 1 / 2 | `overrunFuel` / `overrunFuel2` | %, -100 to 150 (offset -100) | -100 | 0, -60, -80, then -100 |
| Spark cut 1 / 2 | `overrunSparkCut` / `overrunSparkCut2` | %, 0 to 100 | 0 | 0 |
| DBW override 1 / 2 | `overrunDBW` / `overrunDBW2` | %, 0 to 25 (divider 10) | 5.0 | 10, 17, 22.1, then 25 |

[def: overrunRPMBins, overrunIgnition, overrunFuel, overrunSparkCut, overrunDBW; maps: AUDIA3_R32_BUB_FW_3_057_V1].
Base map set 2: fuel -100 everywhere, ignition 0, DBW 5.0 % [maps: AUDIA3_R32_BUB_FW_3_057_V1].

States and sequence [help: Overrun#Overrun]:

- Entry: PPS below Active when PPS below and RPM above Active when RPM above. On a cable throttle PPS equals TPS
  [help: Overrun#Parameters]. The block has no entry delay parameter [menu: Overrun/Parameters].
- Enter ignition ramp: timing moves to the Ignition angle table at Ignition enter rate; fuel still comes from VE with no fuel
  correction; DBW from the override table if Override DBW is on.
- Active: timing from Ignition angle; fuel multiplied by (1 + Fuel corr.): -100 % is a full cut, 0 % no change, 100 % double;
  spark cut from Spark cut (percentage of ignition events) [help: Overrun#Fuelcorr_1, Overrun#Sparkcut1].
- Exit (PPS above Inactive when PPS above, or RPM below Inactive when RPM below): Exit ignition ramp, timing returns at
  Ignition exit rate, fuel correction replaced by Exit fuel enrichment that decays by Exit fuel enrich. decay rate per
  engine cycle [help: Overrun#Parameters].
- Blocked: idle, ALS, blip, cruise control, rev matching or DBW CAN control take precedence (statuses 5 to 10);
  Disable switch gives 11 [enum: overrunStatus]. 3.060 fixed a spark cut fault when blocked by blip
  [pdf: changelog3 p1]. Log: cut sources and DBW target source = Overrun [enum: injCutSrc, sparkCutSrc,
  dbwTargetSource]. Blip and rev matching: [gearbox.md](gearbox.md).
