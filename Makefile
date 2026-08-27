.PHONY: run test lint frontend-dev frontend-check deploy logs status

run:
	uv run auto-doser

test:
	uv run pytest

lint:
	uv run ruff check .

frontend-dev:
	cd frontend && npm run dev

frontend-check:
	cd frontend && npm run lint
	cd frontend && npm run typecheck
	cd frontend && npm run test
	cd frontend && npm run build

deploy:
	./deploy/deploy.sh

logs:
	ssh pi@raspberrypi.local 'journalctl -u auto-doser -f'

status:
	ssh pi@raspberrypi.local 'systemctl status auto-doser'
