PY ?= python3

.PHONY: help demo live serve test verify diff assets clean package

help:
	@echo "make demo     replay the recorded snapshot (no network, no key)"
	@echo "make live     measure the desk against the network now"
	@echo "make serve    dashboard + mint box for the last report on :8000"
	@echo "make test     run the full suite (590 tests, no network)"
	@echo "make verify   print what each data source answers right now"
	@echo "make diff     compare live_output/report.json with demo_output/report.json"
	@echo "make assets   re-render docs/assets from a real run (needs Pillow)"
	@echo "make package  build ../../downloads/soundings-v95.tar.gz"

demo:
	$(PY) -m soundings demo

live:
	$(PY) -m soundings scan --live --out live_output

serve:
	$(PY) -m soundings serve --port 8000

test:
	$(PY) -m unittest discover -s tests -t . -v

verify:
	$(PY) -m soundings verify --live

diff:
	$(PY) -m soundings diff live_output/report.json demo_output/report.json

assets:
	$(PY) scripts/render_assets.py

clean:
	rm -rf demo_output/*.json demo_output/*.md demo_output/*.svg
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
	find . -name '*.pyc' -delete

package: test demo
	tar --exclude='__pycache__' --exclude='*.pyc' --exclude='.git' --exclude='.env' \
	    -czf ../../downloads/soundings-v95.tar.gz -C .. soundings-95
	@ls -lh ../../downloads/soundings-v95.tar.gz
