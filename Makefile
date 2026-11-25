UV := uv run python -m pipeline.cli
SHOT ?=

.PHONY: setup validate smoke-test radio-cut narration keyframes shots music film report clean-cache shot help

setup:
	$(UV) setup

validate:
	$(UV) validate

smoke-test:
	$(UV) smoke-test

narration:
	$(UV) narration

radio-cut:
	$(UV) radio-cut

keyframes:
	$(UV) keyframes

shots:
	$(UV) shots

music:
	$(UV) music

film:
	$(UV) film

shot:
	@if [ -z "$(SHOT)" ]; then echo "Usage: make shot SHOT=4"; exit 1; fi
	$(UV) keyframes --shot $(SHOT)
	$(UV) shots --shot $(SHOT)

report:
	$(UV) report

clean-cache:
	$(UV) clean-cache

help:
	@echo "Available commands:"
	@echo "  make setup        - Create directories and validate environment"
	@echo "  make validate     - Validate storyboard.json and FFmpeg"
	@echo "  make smoke-test   - Test Gemini, Cloudflare, Kaggle, FFmpeg"
	@echo "  make narration    - Generate Amharic narration WAVs and timing report"
	@echo "  make radio-cut    - Build audio + subtitle prototype"
	@echo "  make keyframes    - Generate character reference and 9 keyframes"
	@echo "  make shots        - Render 9 moving shots (Wan or Ken Burns)"
	@echo "  make music        - Generate 3 instrumental candidates and select score"
	@echo "  make film         - Run complete end-to-end film pipeline"
	@echo "  make shot SHOT=4  - Regenerate a single shot's keyframe and motion"
	@echo "  make report       - Summarize runs.jsonl and validation reports"
	@echo "  make clean-cache  - Clear content-hash cache manifests"
