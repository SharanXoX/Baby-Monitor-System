
import sys
import numpy as np

# PATCH: Patch numpy explicitly
print("Patching numpy...", file=sys.stderr)
try:
    np.object = object
    np.bool = bool
    np.int = int
    np.float = float
    np.typeDict = np.sctypeDict
except AttributeError:
    pass

# Try importing converter
try:
    import tensorflowjs.converters.converter as converter
    print("TFJS imported successfully.", file=sys.stderr)
except Exception as e:
    print(f"TFJS import failed: {e}", file=sys.stderr)
    sys.exit(1)

if __name__ == "__main__":
    print("Running patched converter...", file=sys.stderr)
    try:
        converter.pip_main()
    except Exception as e:
        print(f"Converter execution failed: {e}", file=sys.stderr)
        sys.exit(1)
