.PHONY: run test lint deploy logs status

run:
	uv run auto-doser

test:
	uv run pytest

lint:
	uv run ruff check .

deploy:
	./deploy/deploy.sh

logs:
	ssh pi@raspberrypi.local 'journalctl -u auto-doser -f'

status:
	ssh pi@raspberrypi.local 'systemctl status auto-doser'