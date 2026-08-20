# Pump management
- create pump
- edit pump
- delete pump
- enable / disable pump
- validate pump configuration
- ensure GPIO/channel is valid and not conflicting
- expose pump configuration/status

---

# Calibration
- start calibration
- record calibration start time
- stop calibration
- record elapsed time
- accept measured volume
- calculate ml/s
- validate calibration result
- save calibration value
---
# Dose execution
- receive a dose request
- verify pump is enabled
- verify pump is calibrated
- verify system allows dosing
- verify safety limits
- convert requested ml to runtime
- request exclusive access to pump execution
- start pump
- stop pump after calculated runtime
- guarantee pump shutdown on failure
- report success/failure
---
# Scheduling
- take daily ml target
- take number of doses per day
- calculate volume per dose
- calculate dose times
- determine next future dose
- detect when a dose becomes due
- request dose execution
- recalculate schedule when configuration changes
- ignore missed doses after downtime
---
# Execution coordination
- only one active pump operation at a time
- queue competing dose requests
- execute requests sequentially
- cancel pending requests when required
- know which operation is currently active

---
# Safety
- validate maximum single dose
- validate maximum runtime
- validate calibration bounds
- validate daily limits
- reject unsafe requests
- stop all pumps on critical failure
- prevent operation while faulted
- prevent operation while emergency-stopped
- ensure pump shutdown on exceptions

---
# Emergency stop / fault handling
- receive emergency-stop request
- immediately stop active hardware
- cancel queued work
- prevent new operations
- set system fault/emergency state
- activate fault indication
- require deliberate reset

- receive critical error
- determine whether system must enter fault state
- perform fail-safe shutdown
- expose error reason
---

# Hardware control
- configure GPIO
- configure PWM
- start specific motor
- stop specific motor
- stop all motors
- set PWM duty cycle
- control green/red status LEDs
- initialize outputs safely at startup
- release/disable outputs at shutdown


---

# Persistence
- save pump configuration
- load pump configuration
- save calibration
- save schedule settings
- save relevant system configuration
- possibly save persistent fault/emergency state


---

# Time
- provide current UTC time
- convert between UTC and configured timezone
- calculate local schedule times

---

# System lifecycle
Startup:
- initialize hardware safely
- ensure pumps are OFF
- load configuration
- initialize persistence
- initialize scheduler
- determine future doses
- enter normal operating state

Shutdown:
- stop active pump
- cancel queued operations
- switch all outputs OFF
- shut down cleanly

---

# System status
- is system ready?
- is emergency stop active?
- is there a fault?
- which pump is currently active?
- which pumps are enabled?
- which pumps are calibrated?
- what is the next dose?

---

# API boundary
HTTP request
    ↓
validate external input
    ↓
call application operation
    ↓
convert result/error
    ↓
HTTP response