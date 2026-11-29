# Kodi Library Refresh (fork)

> **This is a fork. I am not the author of this add-on.** Library Refresh was created by Alexey Dzhigir ([LinogeFly](https://github.com/LinogeFly)). The original project is [LinogeFly/kodi-library-refresh](https://github.com/LinogeFly/kodi-library-refresh), and all credit for the add-on belongs there. The license is unchanged (MIT, see [LICENSE](LICENSE)). Please report problems with the changes listed here to this fork, not to the original author.

## Changes in this fork

Based on version 0.1.1 of the original.

### 0.1.2: Disks that get reconnected

When a USB disk disconnects for a moment and gets mounted again, the kernel drops the watches on its directories. Version 0.1.1 doesn't notice that, with two consequences:

- New files are not picked up anymore until Kodi or the add-on is restarted.
- The add-on can hang when it stops, because the watchdog library waits for an event that never comes.

This fork watches the Linux mount table (`/proc/self/mountinfo`). When a media source has been remounted, it is watched again and the video or music library is updated once. The library is not cleaned in that case, so a missing disk doesn't cause entries to be lost. Media sources that get mounted after Kodi has started are watched as well. On other systems than Linux nothing changes.

Tested with watchdog 0.10.2 from the Kodi repository, on LibreELEC 12 (installation and start) and in Kodi 21.3 on Linux with simulated reconnects. With watchdog 7, a reconnect that takes less than about a second can go unnoticed.

The releases of the original don't contain this fix. To get an installable zip file of this fork, run `./release.sh`, it is created in the `dist` directory.

Everything below is the README of the original project, and "I" refers to its author.

---

![GitHub Downloads (all assets, latest release)](https://img.shields.io/github/downloads/LinogeFly/kodi-library-refresh/latest/total)

A service add-on for Kodi that helps to keep its libraries up to date.

The add-on watches for changes in media sources and automatically refreshes Kodi libraries, by performing library scans and clean ups, depending on how exactly files and directories were changed. For example, if new files were added, only library scan would be done, without running a clean up, which should run only if files get deleted or moved.

**Note:** Only local file system sources are currently supported. Network sources support is not yet implemented.

## Features

- Allows to refresh video library, music library, or both.
- Refreshes only when nothing is playing.

### Not yet implemented

- Network media sources.

## Installation

The add-on is not yet published to the official Kodi repository, so you have to install it from zip file for now. I haven't tried to publish the add-on simply because it's not yet finished. The add-on not in the shape I would feel comfortable publishing it. Things that needed to be done before publishing are:

1. More testing. The add-on hasn't been properly tested yet. I covered many use cases with automated tests, but not that many actual people have tried the add-on so far. I want to be sure it works as it should in different Kodi setups.
2. Network sources support. It is an important feature that I would like to get implemented before publishing to the official Kodi repository.

### Install from zip file

1. Download the latest installation file from [here](https://github.com/LinogeFly/kodi-library-refresh/releases/latest). Look for kodi-library-refresh-x.x.x.zip file under Assets.
2. Make sure you have "Unknown resources" setting enabled in Kodi. Find the setting under Settings > System > Add-ons > General section.
3. Go to Settings > Add-ons section, find "Install from zip file" action and then select the zip file you downloaded in step 1.

## Usage

There is almost no configuration for the add-on, and it's done intentionally that way. Just make sure the add-on is installed, enabled and it should work out of the box. The only thing you can configure is what libraries you want to get automatically refreshed. Use "Refresh videos" and "Refresh music" settings to configure that.

**Note:** If you add new media sources, after the add-on has been installed, you need to either restart Kodi or the add-on itself for the new media sources to be picked up by the add-on.

## Credits

Inspired by [Library Watchdog](https://kodi.tv/addons/nexus/service.librarywatchdog) add-on, which unfortunately is not supported anymore.
