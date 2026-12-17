.PHONY: setup dev stop reset test logs simulator
setup:
	./scripts/setup.sh
dev:
	./scripts/dev.sh
stop:
	./scripts/stop.sh
reset:
	./scripts/reset-demo.sh
test:
	./scripts/test.sh
logs:
	@tail -f .runtime/api.log .runtime/web.log
simulator:
	cd simulator && ../apps/api/.venv/bin/python simulate.py --scenario cycle

