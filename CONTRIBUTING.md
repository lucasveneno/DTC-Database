# Contributing to the Automotive DTC Platform

We welcome contributions to help improve the diagnostic coverage and performance of this platform.

## How to Contribute

1. **Bug Reports**: Open an issue describing the bug and steps to reproduce it.
2. **Feature Requests**: Open an issue explaining the proposed feature and its utility.
3. **Data Sources**: If you have access to open-source or public-domain diagnostic datasets, please share them via an issue.
4. **Pull Requests**:
    - Fork the repository.
    - Create a feature branch.
    - Ensure all tests pass (`pytest tests/`).
    - Submit a pull request with a clear description of your changes.

## Development Setup

The platform uses Docker for infrastructure and Python for data processing.

1. Install Docker and Python 3.10+.
2. Initialize the environment:
   ```bash
   ./setup.sh
   ```
3. Run tests:
   ```bash
   python3 -m pytest tests/
   ```

## Coding Standards

- Follow PEP 8 for Python code.
- Ensure all new data fields align with the canonical JSON schema in `schema/dtc.schema.json`.
- Keep documentation clean and professional.

## License

By contributing, you agree that your contributions will be licensed under the project's MIT License.
