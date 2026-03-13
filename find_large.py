import os

with open("large_files_info.txt", "w") as f:
    for dp, dn, fn in os.walk('.'):
        for file in fn:
            try:
                p = os.path.join(dp, file)
                size = os.path.getsize(p)
                if size > 50 * 1024 * 1024:
                    f.write(f"{p} {size}\n")
            except Exception as e:
                pass
