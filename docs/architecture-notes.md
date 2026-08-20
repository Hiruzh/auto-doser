# Components
---
## Pump
### Responsibilities
- Hold pump configuration
- Hold calibration data
- Represent enabled/disabled state

### Possible behaviour
- Enable
- Disable
- Update calibration
- Validate configuration

### Questions
- Should pump control itself?
- Which validation rules belong to pump?
- Should calibration be part of pump or separate?
---

## Dose execution
### Responsibilities
- Validating dose request
- convert ml to pump runtime
- start pump
- stop pump
- shutdown on failure

### Questions:
- Should safety validation happen here or in a separate safety component?
- Should this component control hardware directly or through an abstraction?

---
## Scheduling
### Responsibilities
- calculate dosing times
- calculate dosing amounts
- determine next dose
- recalculate when updated
- detect when a dose becomes due

---
## Execution coordination
### Responsibilities
- make sure only one active pump
- queue dose requests
- execute requests sequentially
- cancel requests
- show status

### Questions
- Should this be a separate part or built in to something else?
- Does Dose Execution own the queue?
- Is calibration also executed through this coordinator?
- What happens to queued work on emergency stop?
- Can a queued request become invalid while waiting?

---

## Safety
### Responsibilities
- validate maximum doses and runtime
- validate calibration results
- validate daily limits
- reject unsafe requests
- stop all pumps on failure
- halt operation while emergency stopped or faulted
- ensure pump shutdown on exceptions, start and shutdown
### Questions:
- Is "Safety" one component, or are safety rules distributed between validation,
  execution and system state?
---


## Hardware control
### Responsibilities
- configure GPIO
- configure PWM
- starting specific motor
- stopping specific motor
- setting PWM duty cycle
- control status led
- initialize outputs at startup and shutdown
### Questions:
- One hardware abstraction or separate interfaces per hardware capability?
---

## Persistence
### Responsibilities
- Saving pump config
- Loading pump config
- Saving calibration
- Saving schedules
- Loading schedules

---

## System lifecycle
### Responsibilities
- intialize hardware safely
- load config
- load schedules
- initialize application state
- initialize persistence
- initialize scheduler
- determine future doses
- enter ready/fault state
- stop all pumps during shutdown
- cancel active/queued operations during shutdown

---

## System state

Possible states:
- Starting
- Ready
- Fault
- Emergency stopped

Responsibilities:
- represent current operating state
- determine which operations are allowed

Questions:
- Do we need an explicit state machine?
- Is dosing/calibrating part of global state or execution state?



---

## API Boundary
### Responsibilities
- later