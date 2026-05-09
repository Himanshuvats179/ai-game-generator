import sys

from src.orchestrator import Orchestrator


def main():
    if len(sys.argv) > 1:
        brief = " ".join(sys.argv[1:]).strip()
    else:
        brief = input("Enter game brief: ").strip()

    orch = Orchestrator()
    result = orch.run(brief)

    print("\n=== FINAL RESULT ===")
    print(result)


if __name__ == "__main__":
    main()