"""Offline Blender fitting and pose audit for the X02 garage shadow."""

from hollow.build import MODEL, SOURCE, generate
from wraith import command
from wraith.verify import Layout

X02 = Layout(MODEL, SOURCE, 5, 3)


def main():
    command.run(__doc__, generate, X02)


if __name__ == "__main__":
    main()
