import subprocess
from contextlib import contextmanager
from pathlib import Path

from ltstatus.tools import Intervals, limited


def run(*args: str | Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, text=True, capture_output=True)


def get_cam_devices() -> list[Path]:
    # TODO should we run this less often?
    result = run("v4l2-ctl", "--list-devices")
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    devs: list[Path] = []
    for entry in result.stdout.splitlines():
        if entry.startswith("\t"):
            devs.append(Path(entry.removeprefix("\t")))
    return devs


# NOTE this is an alternative to get_cam_devices if we believe in the FHS with things always at /dev/video* and /dev/media*
def get_devices() -> list[Path]:
    v = list(Path("/dev").glob("video?*"))
    m = list(Path("/dev").glob("media?*"))
    return v + m


def any_video_in_use(devs: list[Path]) -> bool:
    # NOTE /dev/media* are always in use by wireplumber, that doesnt mean they are recording
    # we assume all other devices are video
    devs = [dev for dev in devs if not dev.name.startswith("media")]
    if len(devs) == 0:
        return False
    assert len(devs) > 0  # NOTE `lsof` outputs all system usage if no devices are given
    result = run("lsof", *devs)
    # NOTE lsof fails (returncode) when even just one of the asked-for devices has no usage, so we have to check the output
    return len(result.stdout) > 0


def any_audio_in_use() -> bool:
    # NOTE maybe this is shaky because it relies on all mics registering with asound? I dont know if that is guaranteed
    infos: list[Path] = list(Path("/proc/asound").glob("*/*/*/info"))
    if not infos:
        return False
    result = run("grep", "--files-with-matches", "CAPTURE", *infos)
    if result.returncode != 0:
        return False
    devs: list[Path] = [Path(p).with_name("status") for p in result.stdout.splitlines()]
    if not devs:
        return False
    result = run("grep", "--quiet", "RUNNING", *devs)
    return result.returncode == 0


@contextmanager
def monitor():
    @limited(seconds=10)
    def fn() -> str:
        devs: list[Path] = get_cam_devices()
        if not devs:
            return ""
        if any_video_in_use(devs):
            return "cam on"
        if any_audio_in_use():
            return "mic on"
        return ""
        # return "cam off"

    yield fn
