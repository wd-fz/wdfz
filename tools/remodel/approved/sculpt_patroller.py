"""Offline Blender fitting and pose audit for the X01 patrol figure."""

from wraith import command
from wraith.build import generate
from wraith.verify import X01


def main():
    command.run(__doc__, generate, X01)


if __name__ == "__main__":
    main()
