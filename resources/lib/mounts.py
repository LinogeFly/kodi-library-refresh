import os
import re
import select
import threading
import resources.lib.logging as logging

MOUNT_INFO = "/proc/self/mountinfo"


def getMountId(path):
    """
    Identifies the mount that the path is currently on, or None if that is not
    known (any other system than Linux). A device number wouldn't do, as a disk
    usually gets the same one back when it is reconnected.
    """

    try:
        with open(MOUNT_INFO, encoding="utf-8", errors="surrogateescape") as f:
            lines = f.readlines()
    except OSError:
        return None

    realPath = os.path.realpath(path)
    result, longest = None, -1
    for line in lines:
        fields = line.split()
        mountPoint = _unescape(fields[4])
        isParent = realPath == mountPoint or realPath.startswith(mountPoint.rstrip("/") + "/")
        # With the same mount point, the later one lies on top
        if isParent and len(mountPoint) >= longest:
            result, longest = (fields[0], fields[2]), len(mountPoint)

    return result


def _unescape(text):
    return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), text)


class MountMonitor:
    """
    Calls back after something has been mounted or unmounted. Does nothing on
    systems other than Linux.
    """

    # Changes come in bursts and a disk needs a moment until it is usable
    SETTLE_WAIT = 1

    def __init__(self, onChange):
        self.logger = logging.getLogger(self)
        self.onChange = onChange
        self.thread = None

    def __enter__(self):
        if not hasattr(select, "poll") or not os.path.exists(MOUNT_INFO):
            self.logger.debug("Watching for mounts is not supported on this system.")
            return self

        self.stopRead, self.stopWrite = os.pipe()
        self.mountInfo = open(MOUNT_INFO, "rb")
        self.thread = threading.Thread(target=self._run)
        self.thread.start()

        return self

    def __exit__(self, *args):
        if self.thread is None:
            return

        os.write(self.stopWrite, b"x")
        self.thread.join()
        self.mountInfo.close()
        os.close(self.stopRead)
        os.close(self.stopWrite)

    def _run(self):
        stop = select.poll()
        stop.register(self.stopRead, select.POLLIN)

        # The kernel reports a changed mount table as POLLERR and POLLPRI
        changes = select.poll()
        changes.register(self.stopRead, select.POLLIN)
        changes.register(self.mountInfo, select.POLLPRI)

        while True:
            changes.poll()
            if stop.poll(self.SETTLE_WAIT * 1000):
                return
            changes.poll(0)  # Drop the rest of the burst, it gets handled now
            self.onChange()
