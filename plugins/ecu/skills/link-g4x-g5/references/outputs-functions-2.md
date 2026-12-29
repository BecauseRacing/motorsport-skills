# Link G4X and G5: fuel pump control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Fuel Pump Control: modes and prime
- 2. Fuel pump: stepped speed modes
- 3. Fuel pump: Open Loop PWM Control
- 4. Fuel pump: Closed Loop Pressure Control
- 5. Runtime values to log
- 6. Flaws to look for
- 7. Not documented

Low pressure pump only. DI high pressure pump: [fuel-extra-2.md](fuel-extra-2.md). Fuel system type and pressure
correction: [fuel.md](fuel.md). Other output functions: [outputs-functions.md](outputs-functions.md). Pins and
`Active State`: [outputs.md](outputs.md). Wiring: [wiring-outputs.md](wiring-outputs.md).

## 1. Fuel Pump Control: modes and prime

`Speed Control Method` selects the mode [help: fuelpump, nissan_skyline_gtr_fp_speed_co]:

| Mode | Outputs | Speed decided by |
| --- | --- | --- |
| `OFF` | none | - |
| Standard | `Fuel Pump Relay Output` | on or off |
| Two Speed Relay Control | relay + `Fuel Pump Speed Relay Output` | rpm or injector duty |
| Three Speed Relay Control | relay + `Fuel Pump Speed Relay 1 Output` + `Fuel Pump Speed Relay 2 Output` | rpm or injector duty |
| Three Speed PWM Module | `Fuel Pump PWM Output` | rpm or injector duty: 33, 66 or 100% |
| Open Loop PWM Control | `Fuel Pump PWM Output` | table on injector duty |
| Closed Loop Pressure Control | `Fuel Pump PWM Output` | PID on measured `Fuel Pressure` |

- `Prime Time` runs at key-on in every mode; typical 3 s. Once engine speed is detected (cranking included) the
  pump runs until the engine stops [help: fuelpump].
- Prime is at maximum speed in modes without a `Prime Duty Cycle` setting [help: fuelpump].
- When engine speed is lost, the pump stops: a trigger dropout on the run stops fuel delivery as well as injection
  [assumed: "until the engine stops"].
- "Fuel flow" in the setting descriptions is injector duty cycle, not a volume flow [help: fuelpump]. The
  runtime is `Inj Duty Cycle` on the fuel pump help page and in the `.rtcr` file, `Injector Duty Cycle` on the
  runtime page [help: fuelpump, fuel_runtimes] [pclink: DefaultParameterConfig.rtcr]. The Nissan
  page writes the unit as %FF [help: nissan_skyline_gtr_fp_speed_co]. It does not see fuel from staged injectors unless duty covers them [assumed: the help does not say which bank counts].
- PWM modes need a real speed controller; a solid state relay cannot switch fast enough [help: fuelpump].
- Firmware [help: ecu_firmware_version_information]: closed loop mode added and the 3 speed PWM frequency setting
  fixed in 6.16.15; longer maximum prime in 6.21.12; control rate raised in 6.22.8 from 10 to 125 Hz (closed loop)
  and 10 to 50 Hz (open loop), with I and D multipliers adjusted; Voodoo Neo prime fault when USB power came before
  12 V fixed in 7.8.2.

## 2. Fuel pump: stepped speed modes

All [help: fuelpump]. Hysteresis is fixed: 2% injector duty and 50 rpm. The higher speed wins because the terms are
ORed.

| Mode | Change | Condition |
| --- | --- | --- |
| Two speed | low to high | `Inj Duty Cycle` > `Inj DC X Over` **or** rpm > `Eng Speed X Over` |
| Three speed | low to medium | rpm > `Low -> Med RPM` **or** duty > `Low -> Med Duty Cycle` |
| Three speed | medium to high | rpm > `Med -> High RPM` **or** duty > `Med -> High Duty Cycle` |

Three speed relay states [img: fuelpump3stage.png]:

| Speed | Relay | Speed Relay 1 | Speed Relay 2 |
| --- | --- | --- | --- |
| Low | Active | Inactive | Inactive |
| Medium | Active | Active | Inactive |
| High | Active | Active | Active |

- The `Three Speed PWM Module` uses the same thresholds plus `PWM Frequency`; duty 33 / 66 / 100% [help: fuelpump].
- Because of the OR, a low rpm threshold cancels the duty threshold above it, and the other way round.

Nissan Skyline GTR fuel pump module (FPCM) [help: nissan_skyline_gtr_fp_speed_co] [img: hmfile_hash_4325cea5.png]:

| Setting | Vendor example |
| --- | --- |
| Mode | Three Speed Relay Control |
| `Fuel Pump Relay Output` | Aux 6 |
| `Fuel Pump Speed Relay 1 Output` | Aux 2 = FPCM 1, `Active State` High |
| `Fuel Pump Speed Relay 2 Output` | Aux 1 = FPCM 2, `Active State` High |
| `Prime Time` | 3.0 s |
| `Low -> Med RPM` / `Low -> Med Duty Cycle` | 1500 rpm / 10 %FF |
| `Med -> High RPM` / `Med -> High Duty Cycle` | 2500 rpm / 22 %FF |

FPCM1 / FPCM2: Low/Low and Low/High = low speed, High/Low = medium, High/High = high. Pump voltage check: battery
voltage = high, three quarters = medium, half = low. Both speed lines are High during prime, so prime is at full
speed [help: nissan_skyline_gtr_fp_speed_co]. The two aux numbers are crossed on purpose; swapping them gives low
speed where medium is expected.

## 3. Fuel pump: Open Loop PWM Control

For systems with a mechanical regulator: the aim is constant return flow, less heat and noise [help: fuelpump].

`FP Speed (%DC)` = `Fuel Pump Duty Cycle Table` x `Multiplier` + `Offset`, then clamped between `Min DC Clamp` and
`Max DC Clamp` [help: fuelpump].

| Setting | Detail [help: fuelpump] |
| --- | --- |
| `Fuel Pump Duty Cycle Table` | Desired pump **speed** %, on injector duty; X axis points adjustable. 100% = full speed |
| `Multiplier` | Module input per % speed. Module needs 40% for 80% speed: 0.5 |
| `Offset` | Added after the multiplier. Module needs 40% for 50% speed: -10% |
| `Prime Duty Cycle`, `Pump Off DC` | Sent **unclamped, without multiplier or offset**: enter module duty, not pump speed |
| `Min DC Clamp` | Most pumps stall below about 20%; stay well above the pump's stall duty |
| `Max DC Clamp` | Some modules report an error with too much duty, for example above 95% |
| `PWM Frequency` | Set to the module's requirement |

- Example: multiplier 0.5 and a table value of 100 sends 50%, but `Prime Duty Cycle` = 100 sends 100% to the
  module.
- A module that treats 0% (or a constant level) as a fault or as "full speed" needs the right `Pump Off DC` and
  `Active State` together [assumed: check the module's data].

## 4. Fuel pump: Closed Loop Pressure Control

For returnless systems: no regulator, only a small bleed [help: fuelpump]. Needs a calibrated `Fuel Pressure`
sensor. Set `Speed Control Method` to closed loop [help: fuelpump].

| Setting | Detail [help: fuelpump] |
| --- | --- |
| `Fuel Pressure Target Table` | Target from the interpolated table, typically load and rpm |
| `Startup Override Pressure` | Replaces the table while 0 < rpm < 400. Purges air; some DI high pressure pumps need it |
| `Fuel Pump Duty Cycle Table` | Feed forward. Tune it first with all gains at 0, then add P, I, D |
| `Proportional Gain`, `Integral Gain`, `Derivative Gain` | Correct around the feed forward value |
| `Min DC Clamp`, `Max DC Clamp` | Apply while running only |
| `Prime Duty Cycle`, `Pump Off DC` | Not clamped |

- `Multiplier` and `Offset` are listed for open loop only. In this mode the table is output duty itself [assumed:
  neither the setting list nor the text mentions scaling].
- Gains made before 6.22.8 were tuned for a 10 Hz loop, now 125 Hz: re-check the step response
  [help: ecu_firmware_version_information].
- The live P, I, D, feed forward and integral limits are visible in PID Setup under `Fuel Pump (Closed Loop Mode)`
  [help: pid_setup].
- With no manifold-referenced regulator, injector differential pressure changes with MAP unless the target table
  follows it. Check the fuel system type and pressure source in [fuel.md](fuel.md).
- What the pump does if the pressure sensor fails is not documented for this function. A sensor stuck low drives
  the duty to `Max DC Clamp`, stuck high to `Min DC Clamp` [assumed: from the PID direction]. Outside the
  input's error window the loop sees the `Error Value` instead [help: analog_pin_settings].

## 5. Runtime values to log

| Runtime | Use |
| --- | --- |
| `FP Speed (%DC)` (log: `FP Speed`) | Duty sent to the module. Non-zero only in the PWM modes [help: auxiliary_output_runtimes, fuelpump] |
| `Fuel Pressure Target` | Non-zero only in closed loop mode [help: auxiliary_output_runtimes] |
| `Fuel Pressure` | Measured pressure; the only proof of delivery here [help: analog_runtimes] |
| `Inj Duty Cycle`, `Engine Speed` | Inputs of the thresholds and the table [help: fuelpump, trigger_runtimes] [pclink: DefaultParameterConfig.rtcr] |
| Status of the relay outputs | Which speed step is commanded [help: auxiliary_output_runtimes] |

## 6. Flaws to look for

- `Prime Duty Cycle` or `Pump Off DC` entered as pump speed instead of module duty (section 3).
- `Min DC Clamp` below the pump's stall duty; `Max DC Clamp` below what full load needs: fuel pressure falls with
  `FP Speed (%DC)` flat at the clamp.
- Three speed modes with the medium threshold above the high threshold: medium speed is never used.
- Closed loop pump: `FP Speed (%DC)` far from the feed forward value at steady state means that the table is wrong
  and the integral does the work.
- A pump output left in `Test`: the pump runs with the engine stopped.

## 7. Not documented

| Open point | What would settle it |
| --- | --- |
| Which side of the threshold the 2% and 50 rpm fuel pump hysteresis lies on | Log rpm and relay status |
| Which injector duty the pump thresholds and table use with staged or DI injection | Log at the change point |
| Closed loop fuel pump behaviour with a failed pressure sensor | Unplug the sensor with the engine off, during prime |
| Whether any speed above 0 rpm starts the pump, or a minimum number of teeth | Log cranking |
| Whether prime repeats when the key is cycled while hold power keeps the ECU awake | Cycle the key and log the output |
