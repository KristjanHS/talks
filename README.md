# talks

| Talk | |
|---|---|
| **[Agents do the typing; I decide how it is checked](agentic-delivery-meetup/)**<br>If I don't read the code my agents write, what makes it trustworthy? | [Web page](https://kristjanhs.github.io/talks/agentic-delivery-meetup/) · [Read](agentic-delivery-meetup/talk.md) · [PDF](agentic-delivery-meetup/talk.pdf) · [PowerPoint](agentic-delivery-meetup/talk.pptx) |

**Read** opens the talk as one Markdown page on GitHub: each slide image, its speaker notes, and its text.

Slides and text are CC BY 4.0 ([LICENSE](LICENSE)).

## Rebuilding

A fresh clone of this repo cannot rebuild a talk. `make build` (see the [Makefile](Makefile)) needs
[slide-pipeline](https://github.com/KristjanHS/slide-pipeline) checked out beside this repo, and
the built deck it starts from. That deck is made from `content/deck/meetup-v2.json` in a private
repo, ai-coding-journey, which is not published. `make check` runs without either; `make test`
needs slide-pipeline's `.venv`.
