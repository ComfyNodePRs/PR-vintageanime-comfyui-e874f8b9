"""VintageAnima custom node. ComfyUI loads this folder."""

import importlib.util
import os

_ROOT = os.path.dirname(os.path.realpath(__file__))
_SPEC = importlib.util.spec_from_file_location(
    "vintageanima_node",
    os.path.join(_ROOT, "vintageanima.py"),
)
_NODE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_NODE)

WEB_DIRECTORY = "./web"


async def comfy_entrypoint():
    return _NODE.VintageAnimaExtension()
