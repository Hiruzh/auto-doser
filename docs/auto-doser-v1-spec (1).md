# Auto Doser --- Version 1 System Specification

## 1. Purpose

Auto Doser is a Raspberry Pi based automatic liquid dosing system
intended to control multiple peristaltic dosing pumps.

The system shall allow a user to:

-   configure any number of dosing pumps supported by the hardware;
-   calibrate each pump independently;
-   define a daily dosing volume for each pump;
-   divide that volume into a configurable number of evenly distributed
    doses;
-   manually trigger dosing;
-   monitor system state through a web interface;
-   stop all pumps immediately if required.

The software architecture shall not impose a fixed pump count. In
practical installations, approximately 1--6 pumps are expected.

Version 1 is a standalone appliance. The Raspberry Pi is responsible for
scheduling, persistence, frontend/API, and direct hardware control.

## 2. Hardware platform

### 2.1 Main controller

Target platform:

-   Raspberry Pi Zero 2 W
-   Raspberry Pi OS / Debian Linux
-   Python 3.13+
-   systemd-managed application

### 2.2 Pumps

Each dosing channel consists of:

-   a peristaltic pump;
-   a brushed DC motor;
-   a motor controller capable of PWM control;
-   one Raspberry Pi control channel.

Pump speed shall be configurable in software but is expected to remain
constant during normal operation.

An initial value of approximately 30% PWM may be used during
development, but this is not a fixed specification until experimentally
determined.

Volume control shall be performed by controlling pump run time, not
dynamically varying pump speed.

``` text
Requested volume
      ↓
Calibration value in ml/s
      ↓
Required run time
      ↓
Run pump at configured fixed PWM
```

## 3. Pump model

Each configured pump shall have at least:

-   unique ID;
-   user-visible name;
-   GPIO/control channel;
-   PWM duty cycle;
-   calibration value in ml/s;
-   enabled/disabled state;
-   optional display colour;
-   daily target volume in ml;
-   number of doses per 24 hours.

Hardware channel configuration should be editable through the frontend
where practical.

Changing GPIO configuration will be an uncommon operation, but storing
it as configuration rather than hardcoding it makes the application
hardware-independent.

## 4. Calibration

Calibration shall be performed independently for each pump.

The user flow shall be:

1.  User selects a pump.
2.  User chooses **Calibrate**.
3.  Calibration interface displays **Start** and **Stop**.
4.  User places the pump outlet in a measuring vessel.
5.  User presses **Start**.
6.  Pump starts at its configured normal PWM duty cycle.
7.  System records calibration start time.
8.  User presses **Stop**.
9.  Pump stops immediately.
10. System records elapsed run time.
11. User enters measured pumped volume in ml.
12. System calculates `flow_rate = measured_volume / elapsed_time`.

Example:

``` text
Pump run time:      20.0 s
Measured volume:    15.0 ml
Calibration:        0.75 ml/s
```

All automatic volume calculations for that pump shall use this value.

A pump without valid calibration shall not be allowed to perform
scheduled volume-based dosing.

Manual timed motor control may still be permitted during calibration.

## 5. Automatic dosing

For each pump, the user configures a daily volume in ml and a number of
doses per day.

The application calculates:

``` text
Volume per dose = daily volume / number of doses
```

and distributes the doses evenly across 24 hours.

Example:

``` text
Daily volume:       24 ml
Doses per day:      6
Dose volume:        4 ml
Dose interval:      4 hours
```

A pump has one active dosing schedule in version 1.

## 6. Schedule changes

If the user changes daily volume, number of daily doses, or pump
calibration, the schedule shall be recalculated immediately.

Already completed doses are not reversed or compensated. The new
configuration applies to future doses.

Version 1 does not attempt to enforce an exact cumulative daily total
after a mid-day configuration change.

## 7. Missed doses

Missed doses shall be ignored.

If the application or Raspberry Pi is unavailable when a scheduled dose
should occur, no catch-up dose shall be executed. The next normally
scheduled dose proceeds as usual.

This is an intentional safety decision. The system prioritizes avoiding
overdosing over guaranteeing that every scheduled dose occurs.

## 8. Dose execution identity

Every scheduled dose shall have a deterministic scheduled execution
time.

The scheduler shall track whether a scheduled execution has already been
handled during the current runtime. A schedule event shall never
deliberately be executed twice.

Persistence of historical dose events is not required in v1.

Because missed doses are explicitly discarded after outages, the
application does not need to reconstruct or replay previous schedule
events after restart.

## 9. Concurrent pump operation

Version 1 shall execute only one pump at a time.

If two pumps are scheduled for the same instant, they shall be queued
and executed sequentially.

Reasons include lower peak current draw, simpler power-supply
requirements, less electrical interference, simpler failure handling,
and simpler emergency-stop behaviour.

The architecture should not unnecessarily prevent future parallel
operation.

## 10. Manual dosing

The frontend shall allow the user to manually request a dose from any
enabled and calibrated pump.

Manual dosing shall pass through the same safety validation and dosing
mechanism as scheduled doses and must not bypass safety limits.

A dedicated priming mode is not required in version 1.

## 11. Safety philosophy

The safety philosophy of Auto Doser is:

> Failure to dose is acceptable. Uncontrolled overdosing is not.

Any ambiguous or unsafe condition should therefore result in all pumps
being switched off rather than attempting to continue operation.

## 12. Pump fail-safe behaviour

At application startup, every pump output shall explicitly be placed
into the OFF state before normal operation begins.

On normal application shutdown, every pump shall be switched OFF.

If an exception occurs during a dosing operation, the application shall
attempt to switch all pumps OFF immediately.

Pump execution logic shall use guaranteed cleanup semantics so stopping
the motor does not depend on the happy path completing.

Conceptually:

``` python
turn_pump_on()

try:
    perform_dose()
finally:
    turn_pump_off()
```

A pump must never be left running merely because application logic
raised an exception.

## 13. Emergency stop

The frontend shall contain a global **Emergency Stop / Stop All Pumps**
function.

Activating it shall:

1.  immediately disable all pump outputs;
2.  cancel any current dosing operation;
3.  prevent queued dosing operations from beginning;
4.  place the application into a stopped/fault state requiring
    deliberate recovery.

Emergency stop shall take priority over all normal application
operations.

## 14. Safety limits

Every pump shall have hard runtime and volume safety limits.

At minimum, the system shall support:

### Maximum single dose

A configurable maximum amount that may be dispensed by one operation. A
request above this value shall be rejected before the pump starts.

### Maximum continuous runtime

A pump may never run continuously longer than a configured maximum time.

An initial development limit may be 120 seconds. This acts as a final
guard against calculation bugs, invalid calibration values, corrupted
configuration, or scheduler bugs.

### Calibration sanity validation

Calibration values shall have configurable reasonable bounds. Zero,
negative, or unreasonably high flow rates shall be rejected.

### Daily safety limit

Each pump should support a configurable maximum permitted daily target
volume, distinct from the normal daily schedule.

Safety limits should initially have conservative defaults and may later
be exposed through an advanced configuration interface.

## 15. Frontend

Version 1 shall provide a responsive web frontend for mobile phones,
desktop browsers, and tablets.

The frontend is accessed over the local network. No internet-facing
access is required.

Remote access, where needed, is expected to be provided by the user's
existing VPN/network infrastructure.

Authentication is not required in v1.

## 16. API

The backend shall expose a structured HTTP API. The frontend shall
consume the same API.

The API should provide operations covering at least:

-   list pumps;
-   create/configure pump;
-   enable/disable pump;
-   request manual dose;
-   start calibration;
-   stop calibration;
-   save calibration result;
-   configure schedule;
-   retrieve current system status;
-   emergency stop.

This separation allows future integrations such as Home Assistant,
another frontend, automation systems, or future central hub software.

## 17. Persistence

SQLite shall be used for persistent local application data.

The database resides on the Raspberry Pi.

Expected write volume is extremely low and is not considered a
significant SD-card endurance concern.

Data stored shall include at minimum:

-   pump configuration;
-   calibration values;
-   dosing schedule settings;
-   system configuration;
-   relevant persistent fault state if required.

Dose history is not required in v1.

The application shall not perform unnecessary periodic database writes.
State shall be written only when actual persistent state changes.

## 18. Time handling

Linux system time shall be synchronized using normal network time
synchronization/NTP.

Internal absolute timestamps shall use UTC.

The application's configured user timezone shall use an IANA timezone
identifier, for example `Europe/Stockholm`.

User-facing schedule times shall be displayed in the configured local
timezone.

Daylight-saving transitions shall be handled through the operating
system/IANA timezone database rather than implementing DST logic
manually.

## 19. Boot and power-loss behaviour

After power loss and restart:

1.  Linux boots normally.
2.  systemd starts Auto Doser automatically.
3.  application initializes hardware outputs to OFF.
4.  application loads configuration from SQLite.
5.  application determines the next future scheduled doses.
6.  missed doses are ignored.
7.  normal operation resumes.

The application shall never automatically execute accumulated missed
doses after startup.

## 20. System status

Version 1 shall expose basic system status in the frontend.

At minimum:

-   application running/healthy;
-   emergency-stop state;
-   pump enabled/disabled state;
-   calibration status;
-   configured daily volume;
-   number of doses per day;
-   next scheduled dose;
-   active dosing operation, if any;
-   currently detected fault.

A detailed historical dashboard is outside the v1 requirement.

## 21. Fault indication

Faults shall initially be visible through frontend status and
application logs.

External notifications such as email, push notifications, Telegram or
Home Assistant are deferred.

The architecture should allow them to be added later through an
event/notification mechanism.

## 22. Physical status indication

Version 1 hardware design shall allow two physical LEDs:

-   **Green LED:** normal operational state.
-   **Red LED:** fault/emergency-stop state.

Exact blinking/status semantics may be defined later.

The software shall expose a simple status-indicator hardware interface
so the LEDs are not coupled directly to application business logic.

## 23. Logging

The application shall use Python's standard logging facilities.

Logs shall be written through stdout/stderr and collected by
systemd/journald.

Important events shall include:

-   application startup;
-   application shutdown;
-   pump dose start;
-   pump dose completion;
-   calibration start/stop;
-   configuration validation failures;
-   emergency stop;
-   hardware failures;
-   unexpected exceptions.

Full permanent dosing history in the database is not required.

## 24. Update and deployment

Version 1 shall not provide software update functionality through the
web UI.

Development/deployment shall use the existing workflow:

``` text
Developer workstation
       ↓
       rsync
       ↓
Raspberry Pi
       ↓
uv sync
       ↓
systemd restart
```

Updates through the frontend may be considered in a future version.

## 25. Configuration philosophy

Configuration is divided conceptually into two categories.

### User configuration

Editable from the frontend:

-   pump name;
-   pump enabled state;
-   daily dosing volume;
-   doses per day;
-   calibration;
-   manual dosing.

### Hardware/system configuration

May initially be configured through the frontend or stored as persistent
application configuration:

-   GPIO/channel;
-   PWM duty cycle;
-   safety maximums;
-   status LED pins.

Hardware configuration changes infrequently and therefore do not need to
dominate the primary UI.

## 26. Non-goals for version 1

Version 1 explicitly does not require:

-   container level tracking;
-   reagent remaining estimates;
-   refill tracking;
-   detailed dosing history;
-   cloud connectivity;
-   internet exposure;
-   authentication;
-   multiple schedules per pump;
-   automatic recovery of missed doses;
-   frontend software updates;
-   email/push notifications;
-   physical screen/buttons;
-   central hub architecture;
-   ESP32/sub-device architecture;
-   distributed database;
-   external database server.

## 27. Architectural requirements

The application architecture shall maintain separation between:

``` text
Frontend / API
       ↓
Application logic
       ↓
Dosing / scheduling logic
       ↓
Hardware abstraction
       ↓
Raspberry Pi hardware
```

Hardware-specific Raspberry Pi code shall not be mixed directly into
scheduling, frontend or domain logic.

This requirement exists primarily for automated testing, simulation on
the development machine, maintainability, and potential future hardware
changes.

The architecture should remain proportional to the project. Abstractions
shall be introduced where they provide a concrete separation of
responsibilities, not merely to follow a design pattern.

## 28. Testing requirements

Most application logic shall be testable without Raspberry Pi hardware.

Automated tests should cover at least:

-   ml → runtime calculation;
-   schedule calculation;
-   configuration changes;
-   calibration calculation;
-   safety-limit rejection;
-   emergency-stop behaviour;
-   pump cleanup after exceptions;
-   sequential execution of simultaneous scheduled doses.

Hardware integration tests may require the Raspberry Pi and are separate
from normal unit tests.

## 29. Open-source goal

The project shall be suitable for publication in a public GitHub
repository.

No passwords, API keys, private network information, SSH keys, or other
secrets may be required in source control.

Long term, another user should be able to construct an Auto Doser using
source code, setup instructions, wiring diagrams, and hardware/BOM
documentation.

This documentation is desirable but is not required to block initial v1
development.

## 30. License

The project should use a permissive open-source license.

MIT is a suitable initial choice unless a different licensing
requirement emerges.

## 31. Version 1 success criteria

Version 1 is considered functionally complete when a user can:

1.  boot the Raspberry Pi;
2.  open Auto Doser from a phone or computer;
3.  configure multiple pumps;
4.  configure hardware channels;
5.  calibrate each pump;
6.  set a daily ml target;
7.  choose number of doses per day;
8.  allow the system to calculate and execute the schedule
    automatically;
9.  manually request a dose;
10. stop all pumps immediately;
11. see current status/fault information;
12. power-cycle the device and have normal future scheduling resume
    automatically.

The overriding correctness requirement is:

> No software failure should intentionally leave a pump running
> uncontrolled.
