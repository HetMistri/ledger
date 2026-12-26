import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
# Import all fixtures from api conftest by exec
import importlib.util

spec = importlib.util.spec_from_file_location("api_conftest", os.path.join(os.path.dirname(__file__), "..", "api", "conftest.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
# expose all
for name in dir(mod):
    if not name.startswith("__"):
        globals()[name] = getattr(mod, name)
# also root conftest
spec2 = importlib.util.spec_from_file_location("root_conftest", os.path.join(os.path.dirname(__file__), "..", "conftest.py"))
mod2 = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(mod2)
for name in dir(mod2):
    if not name.startswith("__"):
        globals()[name] = getattr(mod2, name)
