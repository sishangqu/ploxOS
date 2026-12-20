#!/usr/bin/env python3
import sys, os, time, threading, urllib.request, queue, re

URL = sys.argv[1]
OUT = sys.argv[2]
PROGRESS = sys.argv[3]
WORKERS = int(os.environ.get("DL_WORKERS", "24"))
CHUNK = int(os.environ.get("DL_CHUNK_MB", "16")) * 1024 * 1024

def open_range(url, start, end, timeout=60):
    req = urllib.request.Request(url, headers={
        "Range": f"bytes={start}-{end}",
        "User-Agent": "Mozilla/5.0 ploxOS-benchmark",
    })
    return urllib.request.urlopen(req, timeout=timeout)

def main():
    t0 = time.time()
    with open_range(URL, 0, 0, 30) as r:
        final = r.geturl()
        cr = r.headers.get("Content-Range", "")
        r.read()
    m = re.match(r"bytes \d+-\d+/(\d+)", cr)
    if not m:
        print("NO_TOTAL", cr, flush=True)
        return 3
    total = int(m.group(1))
    print(f"RESOLVED total={total} workers={WORKERS} chunk={CHUNK}", flush=True)
    fd = os.open(OUT, os.O_RDWR | os.O_CREAT | os.O_TRUNC, 0o644)
    os.ftruncate(fd, total)
    q = queue.Queue()
    idx = 0
    start = 0
    while start < total:
        end = min(total - 1, start + CHUNK - 1)
        q.put((idx, start, end))
        idx += 1
        start = end + 1
    lock = threading.Lock()
    done = [0]
    errors = []
    finished_chunks = [0]

    def worker():
        while True:
            try:
                ci, start, end = q.get_nowait()
            except queue.Empty:
                return
            ok = False
            last_err = None
            for attempt in range(6):
                try:
                    with open_range(final, start, end, 90) as r:
                        if r.status not in (200, 206):
                            raise RuntimeError("http_" + str(r.status))
                        pos = start
                        while pos <= end:
                            data = r.read(min(262144, end - pos + 1))
                            if not data:
                                break
                            os.pwrite(fd, data, pos)
                            pos += len(data)
                            with lock:
                                done[0] += len(data)
                    if pos <= end:
                        raise RuntimeError(f"short_{pos-start}_{end-start+1}")
                    ok = True
                    break
                except Exception as e:
                    last_err = repr(e)[:180]
                    if attempt < 5:
                        time.sleep(1.5 + attempt)
            with lock:
                if ok:
                    finished_chunks[0] += 1
                else:
                    errors.append({"chunk": ci, "range": [start, end], "error": last_err})
            q.task_done()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(WORKERS)]
    for t in threads:
        t.start()
    while any(t.is_alive() for t in threads):
        time.sleep(2)
        with lock:
            d = done[0]
            fc = finished_chunks[0]
            errs = len(errors)
        sp = d / max(0.1, time.time() - t0) / 1048576.0
        with open(PROGRESS, "w") as f:
            f.write(f"{time.strftime('%H:%M:%S', time.gmtime())} bytes={d} total={total} speed={sp:.2f}MB/s chunks={fc}/{idx} errors={errs}\n")
    for t in threads:
        t.join()
    with lock:
        d = done[0]
        errs = list(errors)
    os.close(fd)
    sp = d / max(0.1, time.time() - t0) / 1048576.0
    with open(PROGRESS, "w") as f:
        f.write(f"DONE bytes={d}/{total} errors={len(errs)} avg={sp:.2f}MB/s elapsed={time.time()-t0:.1f}s\n")
    if errs or d < total:
        print("DOWNLOAD_ERRORS", errs[:5], d, total, flush=True)
        return 2
    print(f"DOWNLOAD_OK bytes={total} elapsed_s={time.time()-t0:.1f} avg_mb_s={sp:.2f}", flush=True)
    return 0

if __name__ == "__main__":
    sys.exit(main())
