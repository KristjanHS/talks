# Talk outputs: build one talk folder from a built deck, then gate every file before it goes public.
#   make build TALK=<folder> SRC=<deck.pptx>   clean the deck, render PDF + slide images (slide-pipeline),
#                                            write talk.md + index.html, then run the check
#   make check           public scan + the private scan when its gate is checked out beside this repo
#   make check-publish   every file version in every commit, and a missing private scan is an error (run before every push)
#                        needs pdftotext, pdfinfo and qpdf; `make build` also needs pypdf
#   make test            the check's own tests, including that it fails on a planted phrase

SP ?= ../slide-pipeline
PY := $(SP)/.venv/bin/python
TALK ?= agentic-delivery-meetup
BUILD := build/$(TALK)

.PHONY: build check check-publish test

build:
	@test -n "$(SRC)" || { echo "usage: make build TALK=<folder> SRC=<deck.pptx>" >&2; exit 2; }
	@rm -rf $(BUILD) && mkdir -p $(BUILD) $(TALK)
	$(PY) scripts/clean_pptx.py "$(SRC)" $(TALK)/talk.pptx
	$(PY) $(SP)/scripts/deck/validate.py $(TALK)/talk.pptx
	$(PY) $(SP)/scripts/deck/proof.py --render $(TALK)/talk.pptx $(BUILD)
	python3 scripts/scrub_pdf.py $(BUILD)/talk.pdf $(TALK)/talk.pdf
	@rm -rf $(TALK)/slides && mkdir -p $(TALK)/slides && cp $(BUILD)/slide-*.png $(TALK)/slides/
	$(PY) scripts/export_talk.py $(TALK)/talk.pptx $(TALK)
	@$(MAKE) --no-print-directory check

check:
	python3 scripts/check_outputs.py

check-publish:
	python3 scripts/check_outputs.py --require-private --history

test:
	$(PY) -m unittest discover -s tests -q
