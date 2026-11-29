import importlib.util, sys, os, glob
print("sys.executable", sys.executable)
print("PYTHONPATH", os.environ.get("PYTHONPATH"))
spec = importlib.util.find_spec("parcels")
print("parcels from", spec.origin if spec else None)
sp = [p for p in sys.path if "site-packages" in p]
for p in sp:
    hits = glob.glob(os.path.join(p, "parcels*")) + glob.glob(os.path.join(p, "__editable__*parcels*")) + \
        glob.glob(os.path.join(p, "*.pth"))
    print(p, hits)
spec_k = importlib.util.find_spec("kelp")
print("kelp importable in default env:", spec_k.origin if spec_k else None)
