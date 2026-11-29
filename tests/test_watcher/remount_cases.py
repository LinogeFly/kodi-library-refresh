"""
Mounts and unmounts real file systems, so it has to run as root of its own
mount namespace. Not picked up by test discovery, test_remount.py starts it.
"""

import os
import subprocess
import threading
import time
import unittest
from watchdog.observers import inotify_c
import resources.lib.tasks as tasks
from resources.lib.library import MediaSource, MediaType
from resources.lib.mounts import MountMonitor
from resources.lib.watcher import Watcher
from tests.test_watcher.support import WatcherTestCaseBase


class Remount_TestCase(WatcherTestCaseBase, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.mountPoint = os.path.join(self.tempDirPath, "my disk")
        os.mkdir(self.mountPoint)
        self.mounted = 0
        self.source = MediaSource(os.path.join(self.mountPoint, "Serien") + os.sep, MediaType.video)
        self.update = tasks.UpdateLibrary(self.source)

    def tearDown(self):
        while self.mounted:
            self.umount()
        super().tearDown()

    def mount(self):
        subprocess.check_call(["mount", "-t", "tmpfs", "test", self.mountPoint])
        self.mounted += 1
        os.makedirs(os.path.join(self.mountPoint, "Serien", "Show"))

    def umount(self):
        subprocess.check_call(["umount", self.mountPoint])
        self.mounted -= 1

    def waitForUpdate(self, timeout=6):
        end = time.time() + timeout
        while time.time() < end and not self.taskAddMock.called:
            time.sleep(0.05)
        return self.taskAddMock.called

    def assertWatching(self, name):
        time.sleep(1)
        self.taskAddMock.reset_mock()
        with open(os.path.join(self.mountPoint, "Serien", "Show", name), "wb"):
            pass
        self.assertTrue(self.waitForUpdate(), "New file was not noticed: %s" % name)
        self.taskAddMock.assert_called_with(self.update)

    def run_(self, body):
        """Runs the body in its own thread, as a regression here would hang forever."""
        errors = []

        def target():
            try:
                with Watcher(self.taskManagerMock) as watcher, MountMonitor(watcher.refresh):
                    body(watcher)
            except BaseException as e:
                errors.append(e)

        thread = threading.Thread(target=target, daemon=True)
        thread.start()
        thread.join(40)
        if thread.is_alive():
            os.write(2, b"Watcher hangs\n")
            os._exit(1)
        if errors:
            raise errors[0]
        self.assertEqual(threading.active_count(), 1)

    def test_watchesAgainAndUpdates_afterRemount(self):
        self.remountRepeatedly(gap=2)

    @unittest.skipUnless(hasattr(inotify_c, "Inotify"), "lost watches can't be told with this watchdog version")
    def test_watchesAgainAndUpdates_afterQuickRemount(self):
        self.remountRepeatedly(gap=0)

    def remountRepeatedly(self, gap):
        def body(watcher):
            self.mount()
            watcher.watch([self.source])
            for i in range(3):
                self.assertWatching("a%i.mkv" % i)
                self.taskAddMock.reset_mock()
                self.umount()
                time.sleep(gap)
                self.mount()
                self.assertTrue(self.waitForUpdate())
                self.assertEqual({type(c[0][0]) for c in self.taskAddMock.call_args_list}, {tasks.UpdateLibrary})
            self.assertWatching("b.mkv")

        self.run_(body)

    def test_watchesAgain_whenMountedOverTheOldMount(self):
        def body(watcher):
            self.mount()
            watcher.watch([self.source])
            self.assertWatching("a.mkv")
            self.taskAddMock.reset_mock()
            self.mount()
            self.assertTrue(self.waitForUpdate())
            self.assertWatching("b.mkv")

        self.run_(body)

    def test_startsWatching_whenMountedLater(self):
        def body(watcher):
            watcher.watch([self.source])
            self.mount()
            self.assertTrue(self.waitForUpdate())
            self.assertWatching("a.mkv")

        self.run_(body)

    def test_doesNothing_whenUnrelatedMountChanges(self):
        def body(watcher):
            other = os.path.join(self.tempDirPath, "other")
            os.mkdir(other)
            self.mount()
            watcher.watch([self.source])
            time.sleep(2)
            self.taskAddMock.reset_mock()
            subprocess.check_call(["mount", "-t", "tmpfs", "test", other])
            subprocess.check_call(["umount", other])
            self.assertFalse(self.waitForUpdate(3))
            self.assertWatching("a.mkv")

        self.run_(body)

    def test_doesNotAddTasks_whileUnmounted(self):
        def body(watcher):
            self.mount()
            watcher.watch([self.source])
            self.assertWatching("a.mkv")
            time.sleep(1)
            self.taskAddMock.reset_mock()
            self.umount()
            self.assertFalse(self.waitForUpdate(3))

        self.run_(body)

    def test_stops_whenExitingRightAfterUnmount(self):
        def body(watcher):
            self.mount()
            watcher.watch([self.source])
            self.assertWatching("a.mkv")
            self.umount()

        self.run_(body)

    def test_clearsAndWatchesAgain_rightAfterRemount(self):
        def body(watcher):
            self.mount()
            watcher.watch([self.source])
            self.umount()
            self.mount()
            watcher.clear()
            watcher.watch([self.source])
            self.assertWatching("a.mkv")

        self.run_(body)
