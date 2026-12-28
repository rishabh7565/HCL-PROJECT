# Contributing to HCL-PROJECT

Search existing issues first. For a large change, describe the use case before starting. Fork the project and create a branch from main.

Give ordered units, delivered units and dates. Include both the expected on-time and in-full outcomes. Regenerate the dashboard after changing its generator.

## Check your change

Use Python 3.12 in a virtual environment. Run from the project root.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python src/build_interactive_dashboard.py
git diff --exit-code -- dashboard/index.html
```

Keep the pull request focused. Include a regression test for a bug, the checks you ran and a screenshot for visible changes. Use synthetic examples only. Leave secrets, local databases and coverage output out of Git.
