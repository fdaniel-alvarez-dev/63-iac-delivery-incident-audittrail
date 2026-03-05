PY ?= python3
PYTHONPATH := src

.PHONY: setup demo test lint clean

setup:
	@$(PY) -c 'import sys; assert sys.version_info >= (3,11), sys.version'
	@mkdir -p artifacts
	@echo "ok: setup"

demo:
	@PYTHONPATH=$(PYTHONPATH) $(PY) -m portfolio_proof report --examples-dir examples --artifacts-dir artifacts

test:
	@PYTHONPATH=$(PYTHONPATH) $(PY) -m unittest discover -s tests -p 'test_*.py' -v

lint:
	@$(PY) -m compileall -q src tests
	@PYTHONPATH=$(PYTHONPATH) $(PY) -m portfolio_proof validate --examples-dir examples --quiet
	@echo "ok: lint"

clean:
	@rm -rf artifacts
	@find . -type d -name '__pycache__' -prune -exec rm -rf {} +
	@find . -type f -name '*.pyc' -delete
