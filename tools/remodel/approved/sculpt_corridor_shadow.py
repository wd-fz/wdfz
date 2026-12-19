"""Offline Blender fitting and pose audit for the X03 corridor shadow."""

from blank.build import MODEL, SOURCE, generate
from wraith import command
from wraith.verify import Layout

X03 = Layout(MODEL, SOURCE, 5, 3)


def main():
    command.run(__doc__, generate, X03)


if __name__ == "__main__":
    main()
