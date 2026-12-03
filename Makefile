PYTHON ?= python3
.PHONY: verify reproduce
verify:
	npm test
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py'
	$(PYTHON) -m tools.audit
	$(PYTHON) -m comparisons.followup
	$(PYTHON) -m tools.catalog
reproduce:
	mkdir -p .cache
	$(PYTHON) -m tools.data --output .cache/rebuilt-cases.json
	cmp docs/cases.json .cache/rebuilt-cases.json
	$(PYTHON) -m tools.catalog
	$(PYTHON) -m tools.audit
