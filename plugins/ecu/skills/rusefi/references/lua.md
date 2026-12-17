# rusEFI: Lua scripting

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Runtime model
- 2. CAN from Lua
- 3. Sensors and inputs
- 4. Tables, curves, settings, persistence
- 5. Control adjustments
- 6. Pitfalls a tuner from another ECU will hit
- 7. Never do from Lua
- 8. Recipes
- 9. Launch control and vehicle speed from Lua

Lua runs inside the ECU for jobs the built-in features do not cover: custom CAN protocols, OEM
modules, keypads, extra sensors, extra outputs and small control trims. Bus planning is in
[can.md](can.md). Every function listed here exists in `firmware/controllers/lua/lua_hooks*.cpp`
at commit 57e686f unless noted. Propose scripts as text; load one only when the user asks ([SKILL.md](../SKILL.md), section 2).

## 1. Runtime model

- One low-priority thread [fw: controllers/lua/lua.cpp:263]. Loop: run CAN callbacks for every
  queued frame, run one pending console command, call `onTick()`, then sleep one tick period
  [fw: controllers/lua/lua.cpp:305]. The sleep comes after the work, so the real rate is lower than
  the set rate; a slow tick delays CAN handling too.
- `setTickRate(hz)`: clamped 1..2000. Default 200 Hz (5 ms sleep) on every script start
  [fw: controllers/lua/lua.cpp:40] [fw: controllers/lua/lua.cpp:299]. The default was 10 Hz before
  June 2025 [changelog: June 2025]: older scripts and forum posts assume 10 Hz.
- Script source: `luaScript` string, 8000 characters by default; boards override it (10000 Proteus F4 and
  microRusEFI, 13500 Proteus H7, 48000 Proteus F7 and uaEFI Pro) [fw: integration/rusefi_config_shared.txt:46]. TunerStudio cannot edit it ("Use rusEFI console for Lua script editing"):
  use the rusEFI console Lua tab, then burn.
- Any reload (console "Reset", burn of a changed script, `luareset`) builds a new interpreter and
  resets every Lua adjustment: fuel add/mult, timing add/mult, cuts, boost, idle adder, park/neutral,
  rolling launch [fw: controllers/algo/engine.cpp:355]. CAN filters and Lua PWM pins are cleared
  [fw: controllers/lua/lua.cpp:268]. `enableCanTx(false)` is not undone by a reload (`allowCanTx` is
  only set back at ECU start) [fw: controllers/algo/engine.cpp:322].
- Errors: a failing `onTick` or callback is reported as warning `CUSTOM_LUA_ERROR` and skipped; the
  loop continues [fw: controllers/lua/lua.cpp:71]. Values the script set before the error stay in
  force. A script that fails to load leaves Lua stopped until reset.
- Memory: no fixed Lua heap. Lua uses CCM leftovers and RAM3 on F42x, then the shared system heap,
  1 MB extra on some F4 builds with external RAM [fw: controllers/lua/lua_heap.cpp:109]. Console
  `heapinfo` and `luainfo` show use. Out of memory gives `CUSTOM_LUA_ERROR`.
- Libraries: only `math` is loaded. The base library is not: no `tostring`, `tonumber`, `type`,
  `pairs`, `ipairs`, `pcall`, `select`, no `string` or `table` libraries [fw: controllers/lua/lua.cpp:58].
  Integer and float math, bit operators (`& | ~ >> <<`), `..` string concatenation of numbers,
  closures and numeric `for` loops work. `lua_lib.h` has copy-paste helpers (bit ranges, checksums).
- Log channels: "Lua: Tick counter" (`luaInvocationCounter`, must keep rising), "Lua: Last tick
  duration" (`luaLastCycleDuration`, timer ticks), "Lua: Gauge 1".."8" (`luaGauges1`..), "Lua: Fuel add"
  (`lua_fuelAdd`), "Lua: Fuel mult" (`lua_fuelMult`), "Ignition: Lua timing add" (`luaTimingAdd`),
  "Ignition: Lua timing mult" (`luaTimingMult`), "Boost: Lua target add" (`luaTargetAdd`), "Idle: Lua
  Adder" (`luaAdd`), `lua_luaIgnCut`, `lua_luaFuelCut`.

## 2. CAN from Lua

| Call | Meaning |
| --- | --- |
| `txCan(bus, id, ext, data)` | bus 1..N (1 = CAN1), ext 0 = 11-bit, 1 = 29-bit, data = table of up to 8 numbers. DLC = table length [fw: controllers/lua/lua_hooks.cpp:180] |
| `txCan(id, data)` | Short form: CAN1, 11-bit |
| `canRxAdd(id)`, `canRxAdd(bus, id)`, `canRxAdd(id, fn)`, `canRxAdd(bus, id, fn)` | Exact ID filter; no bus = any bus [fw: controllers/lua/lua_hooks.cpp:483] |
| `canRxAddMask(id, mask)` plus `(bus, id, mask)`, `(id, mask, fn)`, `(bus, id, mask, fn)` | Accepts when `(frameId & mask) == id` |
| `onCanRx(bus, id, dlc, data)` | Global callback for filters added without `fn`. bus is 1-based since February 2025 [changelog: February 2025]; data is 1-based |
| `canSetBaud(bus, baud)`, `canSetListenMode(bus, on)` | Runtime change until reboot; error if it fails. `baud` is in bit/s (33000, 50000, 83333, 100000, 125000, 250000, 500000, 666000, 1000000) [fw: hw_layer/drivers/can/can_hw.cpp:416]. The bus is stopped and restarted |
| `enableCanTx(false)` | Blocks every CAN transmit of the ECU, including wideband heater frames and dash presets [fw: hw_layer/drivers/can/can_msg_tx.cpp:434]. Not undone by a script reload |
| `getCanRxDropped()` | Frames lost because the Lua queue was full (not on STM32F4) |
| `crc8_j1850(data, len)` | SAE J1850 CRC8 over the first len bytes |

Limits and traps:
- 48 filters maximum; one more is a critical error [fw: controllers/lua/can_filter.cpp:6].
- The first matching filter wins. Two filters covering one ID: only the first callback runs.
- Filters compare the ID number only: an 11-bit 0x100 and a 29-bit 0x100 both match, and the
  callback cannot tell them apart.
- Queue: 32 frames on STM32F4, 256 on F7/H7, emptied once per tick
  [fw: controllers/lua/lua_can_rx.cpp:34]. A 100 Hz OEM frame plus a few others overflows a 10 Hz
  script on F4. Filter tightly, keep the default 200 Hz, check `getCanRxDropped()`.
- `luaCanRxWorkaround` (Experimental 2): callbacks get the reused global table `global_can_data`
  instead of a fresh one. Bytes beyond the current DLC keep old values. Script must create
  `global_can_data = {}` first, else critical error [fw: controllers/lua/lua_can_rx.cpp:129].
  Useful above about 300 frames/s. The wiki also asks for at least one read of `global_can_data` in the script [wiki: luaCanRxWorkaround].
- `txCan` to a bus without configured pins is a critical error; data values are converted to
  bytes without masking, so mask with `& 0xFF` after `math.floor` (bit operators fail on 12.5).
- Lua TX shares the 32-frame transmit queue per bus with every other sender (see [can.md](can.md)).

## 3. Sensors and inputs

| Call | Meaning |
| --- | --- |
| `getSensor("Clt")` | Converted value or `nil` when invalid [fw: controllers/lua/lua_hooks.cpp:86]. Names are SensorType names, case-insensitive: Rpm, Clt, Iat, Map, Tps1, AcceleratorPedal, Lambda1, VehicleSpeed, BatteryVoltage, OilPressure, FuelPressureHigh, EGT1, DetectedGear, AuxAnalog1..8, LuaGauge1..8, AuxLinear1..4 [fw: controllers/sensors/sensor_type.h]. Unknown name = Lua error |
| `getSensorByIndex(i)`, `getSensorRaw(i)`, `hasSensor(i)` | 0-based SensorType index; raw = volts or input before conversion |
| `getAuxAnalog(i)` | 0-based: 0 = "Lua Analog Inputs" ADC #1 (`auxAnalogInputs1`); volts, no conversion [fw: init/sensor/init_aux.cpp:10] |
| `getDigital(i)` | 0 clutch down, 1 clutch up, 2 brake, 3 A/C button |
| `getAuxDigital(i)` | 0-based `luaDigitalInputPins1`..8; `nil` if pin not set |
| `readPin("PE10")` | Raw pin level |
| `getOutput("name")` | Any output channel by its ini name, in display units |
| `Sensor.new("Name")` | Script becomes that sensor. `:set(v)`, `:invalidate()`, `:setTimeout(ms)` (default 100 ms), `:setRedundant(bool)`. Error if the type is already provided (for example an analog oil pressure input is configured) [fw: controllers/lua/lua_class_adapters.cpp:118]. Keep the object in a variable the script still uses: the destructor unregisters the sensor when it is garbage collected [fw: controllers/lua/lua_class_adapters.cpp:113] |
| `setLuaGauge(i, v)` | 1-based, eight values for logging, GPPWM inputs and table axes. Each goes invalid 5 s after the last call [fw: init/sensor/init_aux.cpp:21]; out-of-range index is ignored silently |

## 4. Tables, curves, settings, persistence

- "Lua Calibrations" menu: 8 named settings `scriptSetting1`..8 (names `scriptSettingName1`..),
  curves `scriptCurve1`..6 (1-2 have 16 points, 3-6 have 8), tables `scriptTable1`..4 (8x8; 3 and 4
  are 0..255 integers, 4 is 10x8) with names `scriptCurveName1`, `scriptTableName1`.
- `findCurveIndex("name")`, `findTableIndex("name")` return a 1-based index or `nil`; resolve once at
  the top of the script. `findSetting("name", default)` returns the setting's VALUE, or `default` when
  no setting has that name [fw: controllers/lua/lua_hooks_util.cpp:81]. `curve(idx, x)`, `table3d(idx, rpmAxisValue,
  loadAxisValue)`: x follows `scriptTable1RpmBins`, y follows `scriptTable1LoadBins`
  [fw: controllers/lua/lua_hooks.cpp:667].
- `getCalibration("name")`, `setCalibration("name", value, bump)`: scalar settings by firmware field
  name; a true `bump` also raises the global configuration version
  [fw: controllers/lua/lua_hooks.cpp:1052]. Nested names use a dot (`injector.flow`, `cranking.rpm`), unlike `.msq` names
  (`injector_flow`). List: `firmware/controllers/lua/generated/value_lookup_generated.md`.
  `setCalibration` changes the live tune; a later burn from TunerStudio stores it.
- `burnConfig()` writes the whole configuration to flash. Flash wears out: call it only on a deliberate
  user action, never periodically. There is no other storage: Lua globals are lost at reload and power off.
- `getTsButtonCount(i)`: click counter of "Lua Button" i, 1-based, 1..10 [fw: controllers/lua/lua_hooks.cpp:698].

## 5. Control adjustments

| Call | Acts on | Lifetime |
| --- | --- | --- |
| `setFuelMult(k)`, `setFuelAdd(g)` | Injection mass = base mass x k + g, grams per injection, before trims [fw: controllers/algo/engine2.cpp:88] | Until changed or reload |
| `setTimingMult(k)`, `setTimingAdd(deg)` | Base timing x k + deg, before later corrections [fw: controllers/algo/ignition/ignition_state.cpp:290] | Until changed |
| `setSparkSkipRatio(r)`, `setSparkHardSkipRatio(r)` | Spark cut fraction 0..1 | Until changed |
| `setIgnDisabled(b)`, `setFuelDisabled(b)`, `setDfcoDisabled(b)` | Cuts / DFCO inhibit | Until changed |
| `setBoostTargetMult(k)`, `setBoostTargetAdd(kPa)`, `setBoostDutyAdd(%)` | Closed-loop boost target in kPa (the "Boost: Lua target add" gauge is labelled percent, but it adds to a kPa target; `setBoostTargetMult` only scales the closed-loop target) and open-loop duty add in percent [fw: controllers/actuators/boost_control.cpp:113] | Until changed |
| `setIdleAdd(%)` | Added to running idle position [fw: controllers/actuators/idle_thread.cpp:189] | Until changed |
| `setIdleRpm(rpm)` | Overwrites the whole `cltIdleRpm` curve (tune data) | Permanent once burned |
| `setEtbAdd(%)`, `setEwgAdd(%)` | Throttle / electric wastegate target | Expires 0.2 s after last call [fw: controllers/actuators/electronic_throttle.cpp:401] |
| `setAccelEnrichment(g)` | Lua AE mode only | Expires 200 ms |
| `setAirmass(g, load%)` | Fuel algorithm "Lua" | Until changed, no timeout |
| Switch states: `setClutchUpState`, `setClutchDownState`, `setBrakePedalState`, `setAcRequestState`, `setTorqueReductionState`, `setLaunchTrigger`, `setRollingLaunchTrigger`, `setParkNeutral`, `setAcDisabled` | Inputs to native logic | Until changed |
| `startPwm(i, hz, duty)`, `setPwmDuty(i, duty)`, `setPwmFreq(i, hz)` | `luaOutputPins1`..8, 0-based i, 1..1000 Hz (clamped), duty 0..1 (`startPwm` errors outside it, `setPwmDuty` clamps) [fw: controllers/lua/lua_hooks.cpp:330] | Pin released at reload |
| `Pid.new(kp, ki, kd, min, max)`, `:get(target, input)`, `:reset()`; `IndustrialPid` | Uses real elapsed time between calls. min and max are cut to whole numbers; min >= max is a critical error [fw: controllers/lua/lua_pid.h:5] | |
| `Timer.new()`, `:reset()`, `:getElapsedSeconds()`; `SignalDebounce.new(s)`; `Biquad.new()` | Timing, debounce, filtering | |
| `stopEngine()`, `startCrankingEngine()`, `getEngineState()` (0 stopped, 1 spinning up or cranking, 2 running) | Start/stop [fw: controllers/lua/lua_hooks.cpp:1036] | |

## 6. Pitfalls a tuner from another ECU will hit

- `getSensor` returns `nil` for a failed sensor; arithmetic on `nil` aborts the tick and leaves the
  previous adjustments in force. Always test for `nil` or use `(getSensor("Clt") or 0)`.
- Adjustments are sticky. Write them every tick from current conditions, not once in an `if`.
- CAN bus numbers are 1-based in Lua, 0-based in many PC tools, "Primary/Secondary" in TunerStudio.
- `print` is limited to about 245 characters, 24 queued lines; printing at 200 Hz drops lines and
  wastes CPU [fw: controllers/lua/lua_hooks_util.cpp:25].
- No `tostring`: write `print("rpm " .. rpm)` (numbers concatenate directly).
- The Lua clock is not exact. Timing-critical frames (cluster counters at 10 ms) jitter by a few ms;
  verify with a capture and `rusefi_can.py summary`.
- A script that writes a sensor already configured in TunerStudio fails at `Sensor.new`.
- Decide on the sensor, not on a cached Lua copy. A script that stores `kph` in a variable and also
  feeds `Sensor.new("VehicleSpeed")` keeps using the last `kph` when the frames stop, while the sensor
  correctly goes invalid after its timeout. Read `getSensor("VehicleSpeed")` (nil when stale) for every
  decision and every frame you forward.
- A Lua bus number only works if that bus has a transceiver. On a base uaEFI, CAN2 is not fitted:
  `txCan(2, ...)` and `canRxAdd(2, ...)` fail silently ([can.md](can.md) section 2).
- CANopen: 0x700 + node is the boot-up frame and then the periodic heartbeat. Code that "restarts on
  0x700 + node" must look at data byte 1 (00 boot-up, 7F pre-operational), see 8.3.

## 7. Never do from Lua

- Never make Lua the only engine protection (oil pressure, overboost, lean cut). Use the firmware
  protections ([protection.md](protection.md)); Lua may stop on an error without anyone noticing.
- Never base a cut, `setFuelMult(0)` or timing change on CAN data without a timeout on that data.
- Never call `burnConfig()` or `setIdleRpm()` periodically; never `setCalibration` in `onTick`.
- Never loop waiting inside `onTick` or a callback. There is no sleep; use `Timer`.
- Never transmit IDs that a live module on that bus also sends, or IDs 0x770000-0x77001F (29-bit,
  byte 0 0x66) or 0x10667 with FF 00 (29-bit): these switch the ECU into QC mode or the bootloader
  ([can.md](can.md) section 9).
- Never forward frames between two buses in both directions for the same IDs (loop).
- Never pass a boolean to `setLaunchTrigger`, `setRollingLaunchTrigger` or `setRollingIdleTrigger` (they need 0/1), or a number to `setParkNeutral` (needs a boolean); both raise a Lua error.
- Never call `startCrankingEngine()` without explicit driver input and interlocks.
- Never leave `enableCanTx(false)` in a script on a car with a CAN wideband.

## 8. Recipes

Tested in the firmware's own Lua interpreter (32-bit numbers, `math` only) with stand-ins for the ECU
functions, including lost messages and held buttons. Not tested on hardware.

### 8.1 Broadcast to a dash with scaling

```lua
-- ID 0x600 on CAN2 every 50 ms: RPM (u16 BE), CLT+40 (u8), MAP 0.1 kPa (u16 BE), battery 0.1 V
local BUS, ID = 2, 0x600
local tx = Timer.new()
local function put16(d, i, v)
  v = math.floor(v)
  if v < 0 then v = 0 elseif v > 0xFFFF then v = 0xFFFF end
  d[i] = v >> 8
  d[i + 1] = v & 0xFF
end
function onTick()
  if tx:getElapsedSeconds() < 0.05 then return end
  tx:reset()
  local d = {0, 0, 0, 0, 0, 0, 0, 0}
  put16(d, 1, getSensor("Rpm") or 0)
  local clt = getSensor("Clt")
  if clt == nil then d[3] = 0xFF else
    local c = math.floor(clt + 40)
    if c < 0 then c = 0 elseif c > 254 then c = 254 end
    d[3] = c
  end
  put16(d, 4, (getSensor("Map") or 0) * 10)
  d[6] = math.floor((getSensor("BatteryVoltage") or 0) * 10) & 0xFF
  txCan(BUS, ID, 0, d)
end
```
0xFF in byte 3 marks an invalid CLT; set the dash to show it as invalid. For a DBC-capable dash prefer the verbose broadcast.

### 8.2 Receive a sensor from CAN

```lua
-- oil pressure module: ID 0x5A0 on CAN1, bytes 1-2 big-endian, 0.1 kPa
local oil = Sensor.new("OilPressure")   -- oil pressure input must be unset in TunerStudio
oil:setTimeout(300)                     -- invalid 300 ms after the last frame
canRxAdd(1, 0x5A0, function(bus, id, dlc, data)
  if dlc >= 2 then oil:set((data[1] * 256 + data[2]) * 0.1) end
end)
function onTick() end
```
Native logic, protections and logging then use oil pressure as if wired. Log "Lua: Tick counter"
and the oil channel to confirm.

### 8.3 CANopen keypad

```lua
-- CANopen keypad on CAN1. Node ID: pick one whose whole block is free (can.md section 17).
-- The common factory node 0x15 sends buttons on 0x195 = rusEFI WBO data range: re-address it.
-- Button bits: check with a capture.
local BUS, NODE = 1, 0x35
local last, mapMode, launchArm = 0, 0, 0
local alive, nmt = Timer.new(), Timer.new()
local seen = false
local function startNode() txCan(BUS, 0x000, 0, {0x01, NODE}) end   -- NMT "start remote node"
-- 0x700+n: boot-up (data 00) once, then heartbeat (05 operational, 7F pre-operational)
canRxAdd(BUS, 0x700 + NODE, function(bus, id, dlc, data)
  if dlc >= 1 and (data[1] == 0x00 or data[1] == 0x7F) then startNode() end
end)
canRxAdd(BUS, 0x180 + NODE, function(bus, id, dlc, data)          -- TPDO1: button bitmap
  if dlc < 1 then return end
  local b = data[1]
  local pressed = b & ~last & 0xFF                                 -- rising edges only
  last = b
  alive:reset()
  if not seen then seen = true; return end                         -- first frame sets the baseline
  if (pressed & 0x01) ~= 0 then mapMode = 1 - mapMode end
  if (pressed & 0x02) ~= 0 then launchArm = 1 - launchArm end
end)
function onTick()
  if not seen and nmt:getElapsedSeconds() > 1 then nmt:reset(); startNode() end
  local lost = (not seen) or alive:getElapsedSeconds() > 1.0       -- keypad silent: safe state
  if lost then launchArm = 0; seen = false end
  if (getSensor("Rpm") or 0) < 100 then launchArm = 0 end          -- disarm when stopped
  setLuaGauge(1, mapMode)                                           -- inputs for GPPWM / tables
  setLuaGauge(2, launchArm)
  setLaunchTrigger(launchArm)                                       -- integer 0/1, not a boolean
end
```
Rules this follows: start the node at boot-up and when it reports pre-operational, but not on every
heartbeat; never reset the button baseline on a heartbeat (a held button would toggle again); take
edges only after a baseline frame; treat silence as "all off". The 1 s keypad timeout assumes the
keypad sends its button frame periodically or has a heartbeat under 1 s; if it sends only on change,
use the heartbeat frame to reset `alive` instead [assumed; check the keypad's transmit type in a
capture]. LED feedback goes to RPDO1 0x200 + n, keypad specific. `setLaunchTrigger` needs
`launchActivationMode` = "Lua"; see section 9 for the speed condition.

### 8.4 Gateway between two buses with rewrite

```lua
-- OEM bus on CAN1, aftermarket bus on CAN2
canRxAdd(1, 0x1A0, function(bus, id, dlc, data)       -- speed, 12-bit LE, 0.1 km/h (example)
  local kph = (data[1] + (data[2] & 0x0F) * 256) * 0.1
  local v = math.floor(kph * 100)                     -- dash wants 0.01 km/h BE
  txCan(2, 0x650, 0, {(v >> 8) & 0xFF, v & 0xFF, 0, 0, 0, 0, 0, 0})
end)
canRxAddMask(1, 0x300, 0x7F0, function(bus, id, dlc, data)  -- copy 0x300-0x30F unchanged
  txCan(2, id, 0, data)
end)
function onTick() end
```
Do not enable `luaCanRxWorkaround` with pass-through: stale bytes would be copied. Every forwarded
frame takes a slot in the Lua queue and in the CAN2 transmit queue.

### 8.5 OEM cluster frame with counter and checksum

```lua
-- example layout: b1 low nibble counter, b2-b3 RPM x4 LE, b8 = XOR of b1..b7
setTickRate(100)
local counter = 0
function onTick()
  local v = math.floor((getSensor("Rpm") or 0) * 4)
  if v > 0xFFFF then v = 0xFFFF end
  local d = {counter, v & 0xFF, v >> 8, 0, 0, 0, 0, 0}
  local x = 0
  for i = 1, 7 do x = x ~ d[i] end
  d[8] = x                      -- or d[8] = crc8_j1850(d, 7) for J1850 modules
  txCan(1, 0x4F1, 0, d)          -- example ID; must not clash (0x5F0 is AiM)
  counter = (counter + 1) & 0x0F
end
```
Find the real layout from a capture of the original ECU: `rusefi_can.py summary` flags counters and
XOR/sum/J1850 checksums. Use a `canNbcType` preset instead if one fits.

### 8.6 Watchdog on a missing message

```lua
local seen, age = false, Timer.new()
local slip = 0
canRxAdd(1, 0x1F0, function(bus, id, dlc, data)   -- ABS wheel speeds (example)
  seen = true
  age:reset()
  slip = data[1]                                   -- decode as needed
end)
function onTick()
  local stale = (not seen) or age:getElapsedSeconds() > 0.3
  if stale then
    setSparkSkipRatio(0)        -- fall back to no traction intervention
    setTimingAdd(0)
    setLuaGauge(8, 1)           -- log/dash flag
  else
    setLuaGauge(8, 0)
    setTimingAdd(-math.min(slip, 10))   -- example only
  end
end
```
Every action driven by CAN data goes in the "not stale" branch, and the stale branch restores neutral
values. Log "Lua: Gauge 8" to see dropouts.

## 9. Launch control and vehicle speed from Lua

- `setLaunchTrigger(0|1)` is the switch input only when `launchActivationMode` = "Lua"
  [fw: controllers/algo/launch_control.cpp:38]. Launch still needs RPM, TPS and speed conditions.
- Speed condition: with `launchSpeedThreshold` = 0 speed is ignored and launch works without any
  vehicle speed sensor [fw: controllers/algo/launch_control.cpp:50]. With a value above 0 (default 30
  kph [fw: controllers/algo/engine_configuration.cpp:511]) launch is allowed only while "Vehicle Speed"
  is valid AND below the threshold [fw: controllers/algo/launch_control.cpp:55]: an invalid or missing
  speed blocks launch. A threshold above 0 is the safer choice when a CAN speed source exists.
- `Sensor.new("VehicleSpeed")` succeeds only when nothing else provides the sensor: no
  `vehicleSpeedSensorInputPin` [fw: init/sensor/init_vehicle_speed_sensor.cpp:21] and `enableCanVss`
  off (CAN VSS registers it) [fw: controllers/can/can_vss.cpp:209]. Call `:setTimeout(ms)` so it goes
  invalid when the source frames stop (default 100 ms is shorter than many ABS frame gaps: use 3 to 5
  times the frame period). Keep the object referenced from a callback or a global.
- The Lua speed then feeds everything that reads vehicle speed: launch, DFCO, gear detection, the
  verbose and AiM frames, OBD.
