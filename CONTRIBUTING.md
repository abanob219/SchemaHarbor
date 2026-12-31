# Contributing to SchemaHarbor

Thanks for exploring SchemaHarbor. It's a local-first, educational document platform. Feedback, small improvements and reproducible bug reports are welcome.

## Start locally

```bash
git clone https://github.com/abanob219/SchemaHarbor.git
cd SchemaHarbor
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ".[test]"
make all
make test
python -m schemaharbor demo --rows 1000
```

Open http://127.0.0.1:8795 and use the locally generated demo key. If you lack a C++ compiler, skip `make all` and `make test`, then run `schemaharbor demo --python-only` instead. CI tests both the native and Python-only wheel paths separately. Only synthetic data should be used in development examples.

## Contribution checklist

- Browse the [roadmap](ROADMAP.md) and open issues; describe your intended change before implementing a large feature.
- Include tests that fail before the fix and pass afterwards.
- Keep the public projection, tenant boundary and read-only MCP contracts intact.
- For benchmarks, state the dataset, environment, test method and limitations; do not claim an improvement without a baseline.
- Remove credentials and private data from reports, screenshots and patches.
- Be transparent about third-party dependencies and meaningful AI assistance. Contributors must understand the changes they submit.

Small pull requests are easier to review. This is a portfolio learning project, so maintenance availability is limited and response times are not guaranteed.

## Security

Do not include sensitive data or details that put others at risk in a public issue. This project is not intended for production sensitive workloads. For a suspected security problem, report a minimal local synthetic reproduction without real credentials or targets. See the project's scope notes in [design documentation](docs/DESIGN.md).

## License

By submitting a contribution, you agree to license it under the repository's MIT license.
