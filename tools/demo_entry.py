"""Windows client demonstration entry point. No enrollment or guest arguments."""

import sys

import launch


def main():
    if sys.platform != "win32" or sys.getwindowsversion().product_type != 1:
        raise SystemExit("The demo requires a Windows client.")
    if sys.argv[1:] not in ([], ["--ui-test", "--no-browser"]):
        raise SystemExit("The demo supports simulation only.")
    launch.main()


if __name__ == "__main__":
    main()
