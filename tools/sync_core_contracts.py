"""Copy the installed FunGround's honest model (funground/core_contracts/honest.py) into
funground_physics/_core_honest.py: python tools/sync_core_contracts.py

physics imports core's module when FunGround is installed. Without FunGround (a bare Python, a browser worker: FP-ADR-0024)
it imports this copy, so the same types and the same test (`untraced`) apply. tests/test_core_contracts.py checks the
copy matches the installed core, byte for byte below the header (FP-ADR-0045).
"""
import pathlib

import funground.core_contracts.honest as core

HEADER = ('# Copied from FunGround\'s funground/core_contracts/honest.py by tools/sync_core_contracts.py: do not edit.\n'
          '# Used only when FunGround is not installed (FP-ADR-0024, FP-ADR-0045).\n')
target = pathlib.Path(__file__).resolve().parent.parent / "funground_physics" / "_core_honest.py"


def main():
    source = pathlib.Path(core.__file__).read_text(encoding="utf-8")
    target.write_text(HEADER + source, encoding="utf-8")
    print(f"{core.__file__} -> {target}")


if __name__ == "__main__":
    main()
