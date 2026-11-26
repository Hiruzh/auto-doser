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
