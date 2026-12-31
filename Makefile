.PHONY: install test lint doctor clean

install:
	python -m pip install -e ".[api,docs]"

test:
	python -m unittest discover -s tests -t . -v

lint:
	python -m compileall -q src tests

doctor:
	python -m autopilot doctor

clean:
	python -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__')]"
