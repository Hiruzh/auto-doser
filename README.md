# Auto Doser

## API authentication

Set `AUTO_DOSER_PASSWORD` in the environment of the FastAPI service to enable
HTTP Basic authentication. The username is `doser`. When serving the built
frontend from FastAPI, the browser prompts for the same credentials that API
clients use. Leaving the variable unset or empty preserves the existing
unauthenticated behavior.

On a systemd installation, put `AUTO_DOSER_PASSWORD` in a root-owned environment
file with mode `0600`, add `EnvironmentFile=` pointing to that file in a drop-in
for `auto-doser.service`, then reload systemd and restart the service. Keep the
password out of Git. Home Assistant can use Basic authentication with the same
username and password.

Use HTTPS when traffic crosses an untrusted network. Basic credentials can be
read in transit over plain HTTP.

## Home Assistant

In HACS, add `https://github.com/Hiruzh/auto-doser` as a custom repository of
type **Integration**. Download **Auto Doser** and restart Home Assistant. Then
open **Settings → Devices & services → Add integration → Auto Doser**. Enter
the doser's local URL (for example `http://raspberrypi.local:8000`) and its
API password. If `.local` names do not resolve from Home Assistant, use the
doser's LAN IP address with port `8000`.

- The main device shows the system state and has a **Stop all pumps** button.
  The button is a network software stop. The integration reports a failure if
  the device does not acknowledge it. To reset a stop, open the doser's web UI.
- Each pump provides readiness, a manual dose volume field and a **Queue manual
  dose** button. Entering a volume alone never starts a pump. A queued dose has
  been accepted by the doser, and may still be waiting to run.
- **Automatic dosing** pauses or resumes an existing schedule. To create, edit,
  or delete it, use the **Auto Doser** schedule actions in **Developer tools →
  Actions** or in a script. Enter the first dose time in UTC. Schedule changes
  are saved and run on the doser.
- Automations can use `auto_doser.dose`, `auto_doser.set_schedule` and
  `auto_doser.remove_schedule`. Select the pump's device, not the parent doser.

Pump setup, calibration and reset are handled in the doser's web UI. The API
provides activity for the whole doser. Individual pump readiness reflects its
enabled and calibrated settings, not whether its motor is currently running.
