"""Run the customer purchase propensity comparison from the repository root."""
import argparse
import json
from labs.structured import cases
from labs.structured_study import study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=4000)
    args = parser.parse_args()
    if args.rows < 1000:
        parser.error("Use at least 1000 synthetic rows")
    # Reuse the original generator so all examples retain identical definitions.
    # The study function fits preprocessing on training rows and chooses any
    # alert threshold on validation rows, leaving test rows untouched.
    case = next(item for item in cases(args.rows) if item[0] == "purchase_propensity")
    print(json.dumps(study(*case), indent=2))


if __name__ == "__main__":
    main()
