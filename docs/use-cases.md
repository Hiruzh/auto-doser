# UC1: Configure pump
### Trigger: 
User adds pump in interface

### Inputs:
- Pump name
- GPIO
- Pump model (optional)
- Notes (optional)

### Flow
1. User clicks "Add new pump"
2. Inputs everything
3. Adds pump
4. Pump is stored
5. Pump appears in ui

### Result
- The pump can now be used for calibration and scheduling

### Failure cases
- Pump name or GPIO is identical to already existing pump

---

# UC2: Calibrate pump
### Trigger: 
User clicks on "calibrate" on a pump

### Inputs 
- Measured volume
- Pump

### Flow
1. User clicks "start calibration"
2. Timer starts
3. User clicks "stop calibration"
4. User inputs the measured volume of the pump
5. The system calculates the clibration value based on the running time and measured volume.
6. The value is saved

### Result
- The pump is now calibrated and ready to be used

### Failure cases
- Pump is busy
- Emergency stop is active
- User inputs invalid measured volume

---

# UC3: Manual dosing
### Trigger: 
User clicks on "dose" on a pump

### Inputs 
- Start dosing
- Volume

### Flow
1. User inputs volume and clicks "start"
2. The system checks for a calibration value on the pump
3. The system requests execution of the validated dose


### Result
- The pump has dosed the correct amount

### Failure cases
- pump not calibrated
- pump disabled
- request volume exceeds safety limit
- emergency stop active
- another pump is currently dosing

---

# UC4: Automatic dosing
### Trigger: 
A schedule starts a task at a certain time.

### Inputs 
- Start dosing
- Volume

### Flow
1. Volume is read from the task
2. The system checks for a calibration value on the pump
3. The system creates a task to pump the requested amount


### Result
- The pump has dosed the correct amount

### Failure cases
- pump not calibrated
- pump disabled
- request volume exceeds safety limit
- emergency stop active
- another pump is currently dosing

---

# UC5: Setting a schedule
### Trigger: 
The user inputs a schedule for a specific pump.

### Inputs 
- Volume per 24 hours
- Amount of dosage times

### Flow
1. To be able to create a schedule - the pump needs to be calibrated 
2. The system calculates the future dose times and dose volume
3. A schedule is made and saved to the pump


### Result
- A schedule is made

### Failure cases
- The pump is not calibrated


---

# UC6: Emergency stop
### Trigger: 
User presses emergency stop

### Inputs 
- 

### Result
- stop all pumps
- reject new dosing
- clear/prevent queue
- set fault/stopped state
- red LED

### Failure cases
- None

# UC7: Fault handling
### Trigger: System detects a critical error

### Result
- stop all pumps
- reject new dosing
- clear/prevent queue
- set fault/stopped state
- red LED

### Failure cases
- None

---

# UC8: Recover from fault or emergency stop
### Trigger:
User resets the system

### Result
- The system resets/restarts, emergency stop is deactivated

---

# UC9: Application startup
### Trigger:
Service starts

### Flow:
- All pumps are shut off
- Read configuration/schedules
- Plan future doses

### Result:
- System is ready

### Failure cases
- Pumps wont shut off(?)
- Bad configuration

---

# UC10: Disable/enable pump
### Trigger:
The user changes the pumps state

### Flow:
- Schedules will be ignored

---

# UC11: View system status
### Trigger
Client asks for status

### Result
- system states
- active pumps
- next doses
- etc

# UC12: Changing schedule
### Trigger
User changes an existing schedule

### Flow
- The new schedule overwrites the old schedule
- The new schedule is effective immediately

