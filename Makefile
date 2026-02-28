# Raspberry Pi 5 Hardware Sensor Project
# ========================================
# Requires: uv (https://docs.astral.sh/uv/)
#
# Usage:
#   make install      — create venv and install all dependencies
#   make lint         — check code style with ruff
#   make format       — auto-format code with ruff
#   make typecheck    — static type checking with ty
#   make test         — run unit tests with pytest
#   make check        — lint + typecheck + test in one shot
#   make example-*    — run individual sensor examples
#   make dashboard    — run the all-sensors dashboard

.PHONY: all install lint format typecheck test check clean \
        example-env example-motion example-distance example-nfc \
        example-camera example-microphone example-speaker dashboard

UV      := uv
RUN     := $(UV) run
SRC     := src/test_hw
EXAMPLES := examples
TESTS   := tests

# ── Display environment for SSH sessions ──────────────────────────────────
# When running via SSH, DISPLAY / WAYLAND_DISPLAY are not exported.
# Pass them explicitly so SDL2 / pygame finds the connected screen.
# On Raspberry Pi OS Bookworm the Wayland socket lives in /run/user/<uid>.
UID     != id -u
XDG     ?= /run/user/$(UID)

# Setting both lets SDL2 pick whichever display server is actually running.
DISPLAY_ENV := DISPLAY=:0 WAYLAND_DISPLAY=wayland-0 XDG_RUNTIME_DIR=$(XDG)

# ── Setup ─────────────────────────────────────────────────────────────────
# --system-site-packages exposes /usr/lib/python3/dist-packages to the venv.
# This is required for picamera2 → libcamera, which is a C++ binding
# installed by apt (python3-libcamera) and cannot be pip-installed.

install:
	$(UV) venv --system-site-packages
	$(UV) sync --all-groups

# ── Code quality ──────────────────────────────────────────────────────────

lint:
	$(RUN) ruff check $(SRC) $(TESTS) $(EXAMPLES)

lint-fix:
	$(RUN) ruff check --fix $(SRC) $(TESTS) $(EXAMPLES)

format:
	$(RUN) ruff format $(SRC) $(TESTS) $(EXAMPLES)

format-check:
	$(RUN) ruff format --check $(SRC) $(TESTS) $(EXAMPLES)

typecheck:
	$(RUN) ty check $(SRC)

# ── Tests ─────────────────────────────────────────────────────────────────

test:
	$(RUN) pytest $(TESTS) -v

test-cov:
	$(RUN) pytest $(TESTS) -v --tb=short --cov=$(SRC) --cov-report=term-missing

# ── Combined check ────────────────────────────────────────────────────────

check: lint format-check typecheck test

# ── Examples ──────────────────────────────────────────────────────────────
# All example targets prefix $(DISPLAY_ENV) so they display on the connected
# screen regardless of whether the shell session is local or over SSH.

example-env:
	@echo "Running BME688 Environmental Sensor demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/01_environment.py

example-motion:
	@echo "Running Qwiic PIR Motion Sensor demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/02_motion.py

example-distance:
	@echo "Running TMF8820 dToF Distance Sensor demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/03_distance.py

example-nfc:
	@echo "Running ST25DV NFC/RFID Tag demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/04_nfc.py

example-camera:
	@echo "Running AI Camera demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/05_camera.py

example-microphone:
	@echo "Running INMP441 Microphone demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/06_microphone.py

example-speaker:
	@echo "Running MAX98357A Speaker demo…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/07_speaker.py

dashboard:
	@echo "Running all-sensors dashboard…"
	$(DISPLAY_ENV) $(RUN) python $(EXAMPLES)/08_dashboard.py

# ── Housekeeping ──────────────────────────────────────────────────────────

clean:
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -name "*.pyc" -delete
	rm -rf .pytest_cache dist build *.egg-info

all: check
