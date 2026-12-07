"""Textures of the item's accessories (R01: the camera and the strap, cut from the close-up panel)."""
import importlib
import paths

importlib.import_module(paths.CFG['accessories']).textures()
