"""
Keeps the laptop cool: pauses heavy jobs for a moment when the processor or the graphics card gets hot, and lets them go on. The results stay the same, it only takes longer.
A pause is never longer than 15 seconds, so that a download doesn't break off. It only touches the processes it is given, and always leaves them running when it ends.

Usage: python scripts/keep_cool.py PID [PID ...]
       python scripts/keep_cool.py run COMMAND ...      starts one job calmly (economical cores, low priority) and watches it. Only one at a time: the next one waits in line
       python scripts/keep_cool.py test
"""
import fcntl
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

HOT, COOL, CARD_HOT, LONGEST, SHORTEST_RUN = 87, 80, 80, 15, 3      # the processor protects itself at 100. Its heat is the mean of the last 5 seconds, because short peaks of a browser say nothing
SLOW_CORES = {8, 9, 10, 11}
FAST = Path(__file__).resolve().parents[1] / "data" / "external" / "FULL_SPEED"
LINE = Path(os.environ.get("HEAVY_LINE") or Path(__file__).resolve().parents[1] / "data" / "external" / "heavy_job.lock")


def fast() -> bool:
    """data/external/FULL_SPEED exists: pauses from 88 C (card 84 C) until 80 C. It was 95 and 90 until the laptop switched itself off on 2026-12-31 after 1.5 hours at 97 C. Still one job at a time, that protects the memory"""
    return FAST.exists()


def decide(paused: bool, since: float, chip: int, card: int) -> bool:
    """Should the jobs be paused now? since: seconds since the last change"""
    if fast():         # a higher limit than the calm mode
        return chip >= 88 or card >= 84 if not paused else since < 30 and (chip > 80 or card > 78)
    if paused:
        return since < LONGEST and (chip > COOL or card >= CARD_HOT)
    return since >= SHORTEST_RUN and (chip >= HOT or card >= CARD_HOT)


def heat() -> tuple[int, int]:
    zone = next(z for z in Path("/sys/class/thermal").glob("thermal_zone*") if (z / "type").read_text().strip() == "x86_pkg_temp")
    r = subprocess.run(["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader"], capture_output=True, text=True)
    return int((zone / "temp").read_text()) // 1000, int(r.stdout.strip()) if r.stdout.strip().isdigit() else 0


def alive(pid: int) -> bool:
    try:
        return Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()[0] != "Z"
    except OSError:
        return False


def watch(pids: list[int], group: bool = False) -> None:
    held = {p: os.pidfd_open(p) for p in pids if alive(p)}      # a held process can never be mixed up with a later one of the same number

    def send(what) -> None:
        if group:       # the job and all its helpers
            try:
                os.killpg(pids[0], what)
            except ProcessLookupError:
                pass
            return
        for fd in held.values():
            try:
                signal.pidfd_send_signal(fd, what)
            except ProcessLookupError:
                pass
    paused, last, rest, begun, seen = False, time.monotonic(), 0.0, time.monotonic(), []
    recent: list[int] = []
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))      # not 0: a stopped job is no success
    try:
        while any(alive(p) for p in held):
            now, (chip, card) = time.monotonic(), heat()
            seen.append(chip)
            recent = (recent + [chip])[-5:]
            chip = sum(recent) // len(recent)
            if (new := decide(paused, now - last, chip, card)) != paused:
                rest += now - last if paused else 0
                paused, last = new, now
                send(signal.SIGSTOP if paused else signal.SIGCONT)
            if len(seen) == 60:
                print(f"{time.strftime('%H:%M')} processor mean {sum(seen) / 60:.0f}, highest {max(seen)} C, card {card} C, paused {rest / (now - begun):.0%} of the time", file=sys.stderr, flush=True)
                seen = []
            time.sleep(1)
    finally:
        send(signal.SIGCONT)


def run(command: list[str]) -> int:
    quick = fast()

    def calm():
        os.sched_setaffinity(0, SLOW_CORES)       # always: one fast core alone takes the processor to 98 C within a second
        if not quick:
            os.nice(10)
    turn = open(LINE, "w")
    fcntl.flock(turn, fcntl.LOCK_EX)      # waits here for its turn. Let go by itself when this program ends, however it ends
    p = subprocess.Popen(command, preexec_fn=calm, start_new_session=True, env={**os.environ, **dict.fromkeys(("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"), "4" if quick else "2")})
    try:
        watch([p.pid], group=True)
    except BaseException:
        os.killpg(p.pid, signal.SIGTERM)
        os.killpg(p.pid, signal.SIGCONT)      # a paused job can't end
        raise
    return p.wait()


def test() -> None:
    global FAST
    FAST = Path("/tmp") / f"heavy_fast_{os.getpid()}"
    FAST.touch()
    assert not decide(False, 10, 87, 83) and decide(False, 10, 88, 60) and decide(False, 10, 60, 84) and not decide(True, 31, 99, 99) and decide(True, 16, 85, 70) and not decide(True, 3, 75, 75)
    FAST.unlink()
    assert decide(False, 10, 90, 50) and decide(False, 10, 60, 85) and not decide(False, 10, 80, 60) and not decide(False, 1, 99, 50)
    assert decide(True, 5, 82, 50) and not decide(True, 5, 78, 50) and not decide(True, 16, 99, 90)
    global heat
    global LINE
    kept, LINE = LINE, Path("/tmp") / f"heavy_test_{os.getpid()}.lock"
    real, heat = heat, lambda: (99, 50)      # always hot: the job must still get to its end, with its own exit code
    begun = time.monotonic()
    code = run([sys.executable, "-c", "import time,sys\nfor _ in range(4): time.sleep(1)\nsys.exit(3)"])
    assert code == 3 and time.monotonic() - begun < 40
    mark = Path(f"/tmp/heavy_helper_{os.getpid()}")      # a helper of the job must pause too: it writes a letter ten times a second, always hot means at most a fifth of the time
    begun = time.monotonic()
    run(["sh", "-c", f"for i in $(seq 40); do printf x >> {mark}; sleep .1; done & wait"])
    took, wrote = time.monotonic() - begun, len(mark.read_text())
    mark.unlink()
    assert wrote == 40 and took > 12, f"the helper was not paused: {took:.0f} s"
    a, b = (subprocess.Popen([sys.executable, __file__, "run", sys.executable, "-c", "import time; print(time.time(), flush=True); time.sleep(2); print(time.time())"], stdout=subprocess.PIPE, text=True,
                             env={**os.environ, "HEAVY_LINE": str(LINE) + "2"}) for _ in range(2))      # a line of its own, not behind the real jobs
    one, two = sorted([float(x) for x in q.communicate()[0].split()] for q in (a, b))
    assert one[1] <= two[0], "two heavy jobs ran at the same time"
    p = subprocess.Popen(["sleep", "30"])
    heat = lambda: (_ for _ in ()).throw(KeyboardInterrupt) if time.monotonic() - begun2 > 6 else (99, 50)
    begun2 = time.monotonic()
    try:
        watch([p.pid])
    except KeyboardInterrupt:
        pass
    time.sleep(.5)      # the signal needs a moment to arrive
    state = Path(f"/proc/{p.pid}/stat").read_text().rpartition(")")[2].split()[0]
    p.kill()
    p.wait()
    assert state == "S", f"a job was left paused: {state}"
    LINE.unlink(missing_ok=True)
    Path(str(LINE) + "2").unlink(missing_ok=True)
    heat, LINE = real, kept
    assert 20 < heat()[0] < 110
    print("ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        test()
    elif sys.argv[1:2] == ["run"] and len(sys.argv) > 2:
        sys.exit(run(sys.argv[2:]))
    elif len(sys.argv) > 1 and all(a.isdigit() for a in sys.argv[1:]):
        watch([int(a) for a in sys.argv[1:]])
    else:
        sys.exit(__doc__)
