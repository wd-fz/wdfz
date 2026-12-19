"""Offline Blender fitting and pose audit for the X04 otherworld teacher."""

from tutor.build import MODEL, SOURCE, generate
from wraith import command
from wraith.verify import Layout

X04 = Layout(MODEL, SOURCE, 5, 3)


def main():
    command.run(__doc__, generate, X04)


if __name__ == "__main__":
    main()
