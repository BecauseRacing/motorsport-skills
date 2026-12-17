# MaxxECU: Lua user scripts

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. Availability and versions
- 2. Runtime model and limits
- 3. Language: present and missing
- 4. API reference
- 5. Binding scripts to the ECU in MTune
- 6. CAN in scripts
- 7. Persistent storage
- 8. Editor, deploy and debugging
- 9. Worked examples
- 10. Contradictions and gaps in the help
- 11. Flaws to look for

Other programmable tools (mini scripts, user outputs, PID and so on) are in [scripting.md](scripting.md).

## 1. Availability and versions

- Hardware: GEN2 only. The help lists MINI, STREET, SPORT, RACE, RACE H20 and PRO as GEN1 without scripting [help: advanced-lua_user_scripts]. GEN2 RACE, GEN2 SPORT and GEN2 TRACK exist [pdf: race-gen2, sport-gen2, track-gen2]. The old and new RACE and SPORT share names. Confirm the generation first ([hardware.md](hardware.md)).
- Language: Lua 5.5 [help: advanced-lua_user_scripts]. The links in the help point to the 5.4 manual as "closest public". The bytecode in the shipped GEN2 plugin tunes starts with the Lua signature and version byte 0x55, which agrees with 5.5 [maps: GEN2 Plugin].
- Version history (MTune build, release date):

| Build | Date | Change |
| --- | --- | --- |
| 1.160 | 2026-04-21 | Lua added: 4 slots [help: software_releases-1_160] |
| 1.160.2 | 2026-05-05 | script AIN functions shown in input summary [help: software_releases-1_160_2] |
| 1.161 | 2026-07-20 | `smooth` and `filter.*`; script RT-values raised to 96 [help: software_releases-1_161] |
| 1.161.3 | 2026-08-22 | memory pool doubled; `can.send` honours the bus argument (before: always the module bus) [help: software_releases-1_161_3] |
| 1.162 | 2026-11-10 | `store.*` persistent storage [help: software_releases-1_162] |
| 1.162.1 | 2026-12-01 | `can.recv` bus numbers corrected from 0/1 to 1/2; `can.send` on bus 2 fixed [help: software_releases-1_162_1] |

- Consequence: a script that uses bus 2 or reads `frame.bus` needs 1.162.1. `store` needs 1.162. `smooth` needs 1.161. Check the firmware that matches MTune: [firmware-versions.md](firmware-versions.md).

## 2. Runtime model and limits

- Four independent slots. Each runs on its own thread, apart from the control loop. Engine functions (injection, ignition) always have priority, a script cannot block them [help: advanced-lua_user_scripts].
- Scripts run in the low-priority superloop. The loop rate is logged as "CPU loop freq" and is typically 2-3 kHz. Heavy non-Lua tasks can stretch a pass to 2 ms, a few times per second. A script therefore runs every 0.3-2 ms [help: advanced-lua_user_scripts]. Do not expect a tighter or fixed period. For timing use `time.since`.
- A loop without `yield()` or `time.delay()` auto-yields after about 1 ms, and drags the loop frequency down for everything else [help: advanced-lua_user_scripts]. `yield()` returns in 0.3-2 ms.
- Variables without `local` become globals, visible to other code in the same slot [help: advanced-lua_user_scripts]. Only `store` is shared across slots (section 7).
- Numbers: integers and floats. Bitwise operations are full 32-bit "as in a standard 32-bit Lua" [help: advanced-lua_user_scripts]. That implies 32-bit integers. Desktop Lua uses 64-bit. Behaviour on overflow is not documented; stay inside 31 bits.
- Memory: a pool, doubled in 1.161.3, size not documented [help: software_releases-1_161_3]. Keep tables and strings small, do not build strings in the loop.
- Slot limits: 10 script outputs, 12 DIN slots, 12 AIN slots, 8 filter slots, 64 stored variables, 96 script RT-values (the API text says 24, see section 10) [help: advanced-lua_user_scripts-api_reference-io, advanced-lua_user_scripts-api_reference-filter, advanced-lua_user_scripts-api_reference-store, software_releases-1_161].
- Not documented: size of the CAN receive queue, what happens on overflow, how a slot behaves after a runtime error, how many instructions per slice, whether a script that reaches its end stays loaded.
- Restart Script resets all variables and state [help: settings-advanced-user_scripts-code].

## 3. Language: present and missing

Present (standard behaviour): base functions (`type`, `tostring`, `tonumber`, `pcall`, `error`, `ipairs`, `pairs` and the rest of the base library), `table`, `string`, `math`, `coroutine`, `print` [help: advanced-lua_user_scripts, advanced-lua_user_scripts-api_reference]. Native bitwise operators `& | ~ << >>` and `~x`, integer division `//` [help: advanced-lua_user_scripts].

Missing compared with normal Lua:
- `io`: the name is taken by the ECU API (`io.set`, `io.pwm`, `io.din`, `io.ain`). No `io.write`, `io.read`, `io.open`.
- `os`: no `os.time`, `os.clock`, `os.date`, `os.exit`. Use `time.now()`.
- `debug`: no `debug.traceback`. Wrap risky code in `pcall` and `print` the message [assumed to work, `pcall` is listed].
- `package`: no `require`.
- `print` goes to the Monitor window, not to standard output [help: advanced-lua_user_scripts-api_reference-print].
- Not mentioned either way: `utf8`, `load`, `dofile`, `collectgarbage`, `select`, `setmetatable` and other base functions beyond those named. Test in Monitor before using. `utf8` is not in the list of included libraries [help: advanced-lua_user_scripts].
- `coroutine` is present and "used internally by yield" [help: advanced-lua_user_scripts]. Do not build your own scheduler on it.

Additions: global `yield()` and global `smooth()`, plus the modules in section 4.

Surprises for a tuner:
- `local count = 0`: here 0 is a real value. The ECU convention that 0 means "not set" does not apply [help: advanced-lua_user_scripts].
- Lua tables count from 1. `frame.data` counts from 0 [help: advanced-lua_user_scripts-api_reference-can].
- `//` is floor division, `/` is always float [help: advanced-lua_user_scripts].
- Not-equal is `~=`; XOR is binary `~`. Mini scripts use `!=` and `^` instead ([scripting.md](scripting.md) section 10).

## 4. API reference

Every function below is documented. Nothing else exists in the ECU API.

time [help: advanced-lua_user_scripts-api_reference-time]:

| Call | Returns | Notes |
| --- | --- | --- |
| `time.now()` | integer ms since ECU boot | wraps at 2^32 ms (49.7 days) |
| `time.since(ts)` | integer ms since `ts` | unsigned 32-bit subtraction, wrap safe. The page says right for intervals under about 24.8 days |
| `time.delay(ms)` | nothing | about `ms`, yields while waiting, the preferred loop timer |
| `yield()` | nothing | hands over, resumes in 0.3-2 ms |

ecu [help: advanced-lua_user_scripts-api_reference-realtimedata]:

| Call | Returns | Notes |
| --- | --- | --- |
| `ecu.get(ch)` | integer | raw internal value, no unit conversion. Use `RTDATA.NAME` constants |
| `ecu.getf(ch)` | float | engineering units (C, kPa, V, ratio) |
| `ecu.set(slot, value)` | nothing | slot 1-24 or `RTDATA.SCRIPT_1`..`RTDATA.SCRIPT_24`. Integer stored as given, clamped to int16. Float divided by the slot's scale, then clamped to -32768..32767. An integer-valued result of `math.min`/`math.max` or integer literals takes the integer path even when you meant a float (see 9.3) |

- The `RTDATA.` names are offered by editor autocomplete. The help prints only a few: `RPM`, `MAP`, `TPS`, `LAMBDA`, `COOLANT_TEMP`, `TARGET_MAP`, `BARO_PRESSURE`, `ENGINE_RUNTIME`, `FUEL_LEVEL`, `FUEL_TEMPERATURE`, `ENGINE_OIL_PRESSURE`, `DIFFERENTIAL_OIL_TEMP`, `USER_AIN1`, `PWM_INPUT_1_FREQUENCY`, `AIN_5_ACTIVE`, `LAMBDA_A`, `LAMBDA_B` [help: advanced-lua_user_scripts-api_reference-realtimedata, advanced-lua_user_scripts-api_reference-filter, advanced-lua_user_scripts-examples, advanced-mini_scripts]. `RTDATA.TPS` and `RTDATA.TARGET_MAP` do not exist in the constants table. The throttle is `RTDATA.THROTTLE_POSITION` (channel 19) and the boost target is `RTDATA.BOOST_TARGET_MAP` (280) [mtune: luaPreProcessor.lut, ecuRealtimeDataDefinitions.xml]. The help examples that use the two wrong names (realtimedata page, Script RT-values page) will not run as printed. All other names listed here exist: RPM 61, MAP 20, LAMBDA 5, COOLANT_TEMP 18, BARO_PRESSURE 95, ENGINE_RUNTIME 69, FUEL_LEVEL 1180, FUEL_TEMPERATURE 247, ENGINE_OIL_PRESSURE 804, DIFFERENTIAL_OIL_TEMP 1005, USER_AIN1 9, PWM_INPUT_1_FREQUENCY 775, AIN_5_ACTIVE 1023, LAMBDA_A 110, LAMBDA_B 111 [mtune: luaPreProcessor.lut]. The table has about 1,895 names, check each in the editor. `SCRIPT_1`..`SCRIPT_24` are 2109..2132 and `SCRIPT_25`..`SCRIPT_96` are 2150..2221, so the 25-96 block is not contiguous with 24 [mtune: luaPreProcessor.lut].
- `ecu.get` for CAN transmit or speed, `ecu.getf` for thresholds [help: advanced-lua_user_scripts-api_reference-realtimedata].
- Raw scale: RPM scale 1, temperatures and MAP 0.1, battery 0.01 [help: settings-advanced-user_tables]. So `ecu.get(RTDATA.COOLANT_TEMP)` is 850 at 85 C. Lambda is 0.001, with raw 1 = warmup and raw 2 = error: `ecu.getf(RTDATA.LAMBDA)` then returns 0.001 or 0.002, which a `< 0.9` test reads as very rich [mtune: ecuRealtimeDataDefinitions.xml]. Throttle position, oil pressure, fuel level and engine runtime are 0.1.
- Script RT channels (id 2109..) are defined with scale 0.1 and range -3200.0..3200.0. The tune setting `UserScript RTVal N Scale` is a drop-down stored as a number, default 0 [mtune: ecuRealtimeDataDefinitions.xml, default2.MaxxECU-save]. The number-to-scale mapping is not documented; the code set inferred for CAN inputs and user tables (0 = 0.1, 101 = 1, 102 = 0.01, 103 = 0.001, [can.md](can.md) section 6) is assumed to apply. One shipped map holds 101 for slot 2 [maps: UserScript RTVal 2 Scale]. Pick the scale in MTune, and a float written with the wrong scale is off by 10x or more.

filter (8 slots) [help: advanced-lua_user_scripts-api_reference-filter]:

| Call | Returns | Notes |
| --- | --- | --- |
| `smooth(slot, raw[, tau])` | float | feed a sample, optionally set tau (omitted: the slot keeps its earlier tau; never configured: not stated), get the filtered value |
| `filter.config(slot, tau)` | nothing | tau seconds. `tau <= 0` is pass-through |
| `filter.input(slot, raw)` | float | feed a sample |
| `filter.get(slot)` | float | last value, no new sample |
| `filter.reset(slot)` | nothing | next sample re-seeds the filter |

- Exponential low-pass: `out = out + alpha*(raw - out)`, alpha derived from tau and the real elapsed time. The result does not depend on how often you call. The first sample seeds the output (no ramp from 0) [help: advanced-lua_user_scripts-api_reference-filter].
- Rough tau: 0.05-0.2 s light, 0.5-2 s heavy [help: advanced-lua_user_scripts-api_reference-filter].
- Whether the 8 filter slots are per script slot or shared is not stated. Do not use the same filter number in two scripts.

io [help: advanced-lua_user_scripts-api_reference-io]:

| Call | Notes |
| --- | --- |
| `io.set(out, state)` | out 1-10, boolean. true = 100 %, false = 0 % |
| `io.pwm(out, duty[, freq])` | out 1-10, duty 0.0-100.0 % in 0.1 % steps, freq 10-20000 Hz integer, default 100. Both clamped |
| `io.din(n, state)` | n 1-12, boolean. Sets a virtual digital input function slot |
| `io.ain(n, value)` | n 1-12. Integer: stored raw, the AIN system is 0.1 scaled (985 means 98.5). Float: multiplied by 10 and rounded (98.5 gives 985) |

- Argument errors (for example `io.din(99, true)`) show in Script error: "DIN nr 99 out of range [1..12]" [help: advanced-lua_user_scripts-api_reference-print].

can [help: advanced-lua_user_scripts-api_reference-can]: see section 6.

store [help: advanced-lua_user_scripts-api_reference-store]: see section 7.

print: `print(...)` to the Script log. `tostring(frame)` gives `CAN(bus=1 id=0x320 dlc=8 data=[0x03 0xE8 ...])` and `tostring(frame.data)` the bytes in hex [help: advanced-lua_user_scripts-api_reference-can].

## 5. Binding scripts to the ECU in MTune

Menu: Advanced, User Scripts. Four pages [help: settings-advanced-user_scripts-code, settings-advanced-user_scripts-input_control, settings-advanced-user_scripts-output_functions, settings-advanced-user_scripts-rtvalues].

- Script Code: "Run user script X" must be on. Description (a name), Edit script button, Save, Deploy, Restart script.
- Input Control, DIN: choose which digital input function each of the 12 `io.din` slots drives (for example AC request/idle up). Tune `UserScript DIN PinFunc 1..12` [maps: UserScript DIN PinFunc 1].
- Input Control, AIN: choose which analog input function each of the 12 `io.ain` slots feeds (for example Engine Oil Pressure, Ethanol sensor). Tune `UserScript AIN AINClass 1..12` [maps: UserScript AIN AINClass 1]. The oil pressure input is 0.1 scaled kPa, so a pressure in kPa times 10 goes in [help: settings-advanced-user_scripts-input_control].
- Output Functions: name each of 10 script outputs (`UserScript Out 1..10 TextName`). Then Outputs, Output Config: assign "Script out X" to the physical pin. Only then `io.set`/`io.pwm` reach a pin [help: settings-advanced-user_scripts-output_functions; maps: UserScript Out 1 TextName].
- Script RT-values: per slot name, unit, scale. They then work in conditions, outputs, axis selections and 4D table axes [help: settings-advanced-user_scripts-rtvalues]. Tune `UserScript RTVal N TextName/TextUnit/Scale`, N up to 96 [maps: UserScript RTVal 96 TextName]. Slots 1-24 exist since 1.160, 25-96 since 1.161 [mtune: ecuSettingsDefinitions.xml].
- Scale decides what a float in `ecu.set` becomes. A float written to a slot with scale 0.1 stores 10 times the value [help: advanced-lua_user_scripts-api_reference-realtimedata, settings-advanced-user_scripts-rtvalues].
- AIN timing: values must be refreshed at least every 100 ms, or they revert to the default input [help: advanced-lua_user_scripts-api_reference-io]. Example 1 in the help calls the fallback a "failsafe 0". The behaviour is that of the "default input", which depends on the function's own failsafe settings. Check them.
- DIN: the ECU expects a steady signal, so call `io.din` every pass. If the CAN source dies, the DIN stays in its last state unless the script ages it out [help: advanced-lua_user_scripts-examples, settings-advanced-user_scripts-input_control]. Example 9.1 shows the fix.
- Whether a DIN function triggered from a script runs through the same debounce path as a pin: not documented.

## 6. CAN in scripts

[help: advanced-lua_user_scripts-api_reference-can]

| Call | Returns | Notes |
| --- | --- | --- |
| `can.filter(id, ...)` | nothing | arguments are integer IDs or tables of IDs, any mix. Call once before the loop. Without a filter no frame is delivered |
| `can.clear()` | nothing | removes all filters of this slot |
| `can.count()` | integer | frames waiting in this slot's queue |
| `can.recv()` | frame or nil | pops the oldest |
| `can.frame(id, bus[, data[, dlc]])` | frame | does not send. `dlc` defaults to the length of `data`, or 0 |
| `can.send(frame)` or `can.send(id, bus, data[, dlc])` | boolean | true if queued, false if the TX buffer is full |

- Frame fields: `.id` 0..0x1FFFFFFF (read/write), `.bus` 1 or 2 (read/write), `.dlc` 0-8 (read/write), `.data` (the object cannot be replaced, bytes can be changed) [help: advanced-lua_user_scripts-api_reference-can].
- `#frame.data` is the DLC. Legacy `can.frame(id, bus, dlc)` with an integer third argument makes a zero-filled frame.
- Each slot has its own queue and filters. Filters are per slot [help: advanced-lua_user_scripts-api_reference-can].
- The `.id` field does not say whether a frame was standard (11-bit) or extended (29-bit), and the help does not describe how the two are filtered when numbers coincide.
- Not documented: whether frames the ECU already consumes (CAN inputs, OEM integrations) also reach a script, the queue depth, the bit rate source (set in the CAN settings, [can.md](can.md)), and the mapping of bus 1 and bus 2 to physical connectors and to the "module bus".
- Endianness is yours to code: big-endian `(d[0] << 8) | d[1]`, little-endian `d[0] | (d[1] << 8)` [help: advanced-lua_user_scripts-examples].
- Bit access: read `(byte >> n) & 1`, set `byte | (1 << n)`, clear `byte & ~(1 << n)` [help: advanced-lua_user_scripts-examples].
- Raw byte writes are not clamped by the help text. A value above 255 in a byte is not described. Mask with `& 0xFF`.
- Signed raw values (temperatures below 0, error terms): the vendor example 3 packs with a clamp to 0..65535, so every negative value goes out as 0. To send two's complement int16 use `v = ecu.get(ch) & 0xFFFF` first, then split high and low byte. Check: -100 gives 0xFF9C, bytes 0xFF, 0x9C.
- Send rate: nothing throttles `can.send`. A loop with `yield()` only will try to send at 1+ kHz and fill the TX buffer. Use `time.delay`.

## 7. Persistent storage

[help: advanced-lua_user_scripts-api_reference-store] (1.162 and later)

| Call | Returns |
| --- | --- |
| `store.read(key)` | value or nil |
| `store.write(key, value)` | true. Bad arguments raise an error |
| `store.clear(key)` | true if removed, false if it did not exist |
| `store.reset()` | nothing. Removes all variables of all slots |

- Up to 64 variables, shared by all four slots. Keys: strings or 32-bit integers. Values: integers, floats, booleans.
- When all 64 are used, a new key replaces the oldest and prints a warning. Updating an existing key does not change its age.
- Saved to flash by a persistence task, "not immediately". Write only when a value changes or on a slow timer, and expect that the last change before a power cut can be lost. The flash endurance and the save interval are not stated.
- Two slots using one key overwrite each other. Prefix keys per script.
- Not documented: whether a tune write, a deploy, or an ECU firmware update clears the store.
- Counters have their own "save when not powered" ([scripting.md](scripting.md) section 6).

## 8. Editor, deploy and debugging

- Editor in MTune: autocomplete and syntax check [help: advanced-lua_user_scripts].
- Save stores the script on the ECU without compiling or running it. Deploy saves, compiles and runs. Monitor opens the live window. A tune can hold a saved script that is not what is running [help: advanced-lua_user_scripts, settings-advanced-user_scripts-code].
- Two logs: "Script error" (runtime errors with line number, argument range errors, syntax problems) and "Script log" (your `print` output) [help: advanced-lua_user_scripts-api_reference-print].
- Method: print values, states and `tostring(frame)`; get a minimal version running first [help: advanced-lua_user_scripts].
- Log script RT-values with the normal logger. The 96 script RT channels are logged like other real-time values. Name them well because log headers use the channel name. See [log-channels.md](log-channels.md).
- Watch "CPU loop freq" in the real-time data to see the cost of a script. A loop that never yields lowers it [help: advanced-lua_user_scripts].
- In the tune file, a script is a `<UserScript name="UserScript N">` element with compiled bytecode and a source text element, plus `UserScript N Enable` and `TextName`. In the shipped GEN2 plugin tunes, the source text elements do not hold readable Lua [maps: GEN2 Plugin]. Plan to keep your source in a file of your own. See [tuning-workflow.md](tuning-workflow.md).
- Slot selection: independent tasks in separate slots keep a CAN error in one from stopping the others, but the help says nothing about error isolation. [assumed]

## 9. Worked examples

Own examples, built only from functions listed in section 4. Numbers, IDs and bits are placeholders. Check every RT slot and function assignment in MTune first.

9.1 CAN bit to a DIN function, aged out when the frame stops (fixes the stuck input that the vendor example leaves):

```lua
can.filter(0x290)
local TIMEOUT_MS = 200
local last_seen = time.now()
local request = false
while true do
  while can.count() > 0 do
    local f = can.recv()
    if f.id == 0x290 then
      request = ((f.data[0] >> 2) & 1) == 1
      last_seen = time.now()
    end
  end
  if time.since(last_seen) > TIMEOUT_MS then
    request = false
  end
  io.din(1, request)
  time.delay(20)
end
```

9.2 Status frame with a rolling counter on bus 2, rate limited, TX failure reported once per second at most (needs 1.162.1 for bus 2):

```lua
local tx = can.frame(0x601, 2, {0, 0, 0, 0, 0, 0, 0, 0})
local counter = 0
local last_warn = time.now()
while true do
  local rpm = ecu.get(RTDATA.RPM)          -- raw, scale 1
  tx.data[0] = counter & 0x0F
  tx.data[1] = (rpm >> 8) & 0xFF
  tx.data[2] = rpm & 0xFF
  if not can.send(tx) and time.since(last_warn) > 1000 then
    print("CAN TX buffer full")
    last_warn = time.now()
  end
  counter = (counter + 1) & 0x0F
  time.delay(20)                           -- 50 Hz
end
```

9.3 Fan on script output 2: smoothed coolant, hysteresis, 100 Hz PWM, duty published to script RT-value 1 (give slot 1 a name, unit % and scale 0.1 first). Duty is 70 % at the 95 C turn-on and 100 % from 100 C:

```lua
local fan_on = false
while true do
  local clt = smooth(1, ecu.getf(RTDATA.COOLANT_TEMP), 1.0)
  if clt >= 95 then
    fan_on = true
  elseif clt <= 90 then
    fan_on = false
  end
  local duty = 0.0                         -- float literals: see note below
  if fan_on then
    duty = math.min(100.0, math.max(40.0, 40.0 + (clt - 90) * 6))
  end
  io.pwm(2, duty, 100)
  ecu.set(1, duty)
  time.delay(100)
end
```

9.4 Engine hours in persistent storage, written once per full running minute, published to script RT-value 2 (integer path: set slot 2 scale to 1 first, else it reads minutes/10; int16 clamps at 32767 minutes = 546 h):

```lua
local minutes = store.read("eh_min")
if minutes == nil then minutes = 0 end
ecu.set(2, minutes)
local t = time.now()
while true do
  if ecu.getf(RTDATA.RPM) > 300 then
    if time.since(t) >= 60000 then
      t = time.now()
      minutes = minutes + 1
      store.write("eh_min", minutes)
      ecu.set(2, minutes)
    end
  else
    t = time.now()          -- a minute counts only if the engine ran for all of it
  end
  time.delay(500)
end
```

Why 9.3 uses `100.0` and `40.0`: `math.min(100, x)` with float x of 100 or more returns the integer 100 (Lua keeps the first argument when no argument is smaller). `ecu.set(1, 100)` is then the integer path and stores raw 100, which a 0.1 slot shows as 10.0 %, exactly when the fan is at full duty. With `100.0` the float path stores raw 1000 = 100.0 %. The same trap applies to any `ecu.set` fed by `math.floor`, `//` or integer constants.

Vendor examples worth reading in the help: CAN sensors into AIN (oil pressure big-endian, ethanol little-endian, 500 ms timeout), OEM button toggle with LED frame back, six RT values over two CAN frames, differential cooler pump and fan, fuel flow from a PWM input with filter [help: advanced-lua_user_scripts-examples, advanced-lua_user_scripts-api_reference-filter].

## 10. Contradictions and gaps in the help

- Script RT-value slots: the API text says `ecu.set` takes slot 1-24 or `RTDATA.SCRIPT_1..24`. 1.161 raised the channels to 96 and the tunes carry 96 names. The constants `RTDATA.SCRIPT_25`..`SCRIPT_96` exist (2150..2221), so `ecu.set(RTDATA.SCRIPT_30, v)` is the likely way. Whether a plain slot number above 24 is accepted is not documented. Test before relying on it [help: advanced-lua_user_scripts-api_reference-realtimedata, software_releases-1_161].
- Wrap interval: `time.now` wraps at 49.7 days, `time.since` is called good under 24.8 days [help: advanced-lua_user_scripts-api_reference-time]. Keep intervals short.
- Threads versus superloop: the overview says each slot runs on its own thread, a later section says Lua runs in the low-priority superloop [help: advanced-lua_user_scripts]. Plan for cooperative sharing.
- Constant names: the help uses `RTDATA.TPS` and `RTDATA.TARGET_MAP`, which are not in the constants table (section 4) [mtune: luaPreProcessor.lut].
- Failsafe: Example 1 says "reverts to failsafe (0)". The API says AIN values "revert to their default input" after 100 ms [help: advanced-lua_user_scripts-examples, advanced-lua_user_scripts-api_reference-io].
- CAN example IDs and bits differ between pages: the AC request bit is bit 2 of byte 4 in the examples page and bit 2 of byte 0 in the input-control page, both for ID 0x290 [help: advanced-lua_user_scripts-examples, settings-advanced-user_scripts-input_control]. They are illustrations, not a real vehicle protocol.
- The page for `io.ain` states 0.1 scaling in general. A target function with a different resolution (lambda is 0.001 in the real-time view) is not discussed [help: advanced-lua_user_scripts-api_reference-io, settings-advanced-user_tables]. Verify in the log.
- Release 1.162 says GEN2 script RT-values were visible on GEN1 and fixed. A GEN1 tune carrying them is a sign of tool or firmware mixing [help: software_releases-1_162].

## 11. Flaws to look for

- A `while true` loop with no `yield()` or `time.delay()`: CPU loop frequency drops for every other task.
- `can.filter` missing or called inside the loop; frames of unfiltered IDs never arrive.
- No age-out on CAN-fed `io.din`/`io.ain`: a dead sender leaves the function stuck (DIN) or the AIN default (AIN, after 100 ms).
- `io.ain` called slower than every 100 ms, or only on change.
- Raw/scaled mix-ups: `ecu.get` compared with a degree value, `ecu.set(1, 98.6)` into a slot whose scale was never set, an `io.ain` float where an integer was meant, or the reverse.
- `frame.data` indexed from 1.
- Bytes above 255 written to `data[]`, no mask.
- Bus 2 used on a build older than 1.162.1; `frame.bus` compared to 0.
- `can.send` return value ignored in a tight loop; no rate limit.
- `store.write` on every pass, shared keys between scripts, `store.reset()` in production code.
- Script outputs never assigned to a pin, a script slot with "Run user script" off, a script saved but never deployed.
- Globals without `local`; the same filter slot used in two scripts.
- Use of `os`, `require`, `io.write`, `debug`: they do not exist.
- Script RT-value above 24 on `ecu.set` with no test behind it.
- A script whose source is not kept outside the ECU.
