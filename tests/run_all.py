"""Bütün testleri çalıştırır:  python -m tests.run_all   (pytest gerekmiyor, 1-2 dk sürüyor)"""
import importlib
import pkgutil
import sys
import time

import tests


def main():
    total, failed = 0, []
    t0 = time.time()
    for m in sorted(x.name for x in pkgutil.iter_modules(tests.__path__) if x.name.startswith("test_")):
        mod = importlib.import_module(f"tests.{m}")
        n = 0
        for k, v in sorted(vars(mod).items()):
            if k.startswith("test_") and callable(v):
                try:
                    v()
                    n += 1
                except Exception as e:                       # noqa: BLE001 - hangi testin kırıldığını yazabilmek için
                    failed.append(f"{m}.{k}: {type(e).__name__}: {e}")
        total += n
        print(f"{m:20s} {n} geçti")
    print(f"\nToplam {total} test geçti, {len(failed)} kırıldı ({time.time() - t0:.0f} s)")
    for f in failed:
        print("  KIRIK:", f)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
