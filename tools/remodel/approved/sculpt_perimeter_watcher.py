"""Offline Blender fitting and pose audit for the X06 perimeter watcher."""

from ledge.build import MODEL, SOURCE, generate
from wraith import command
from wraith.verify import Layout

X06 = Layout(MODEL, SOURCE, 4, 2)


def main():
    command.run(__doc__, generate, X06)


if __name__ == "__main__":
    main()
