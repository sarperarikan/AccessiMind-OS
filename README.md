<div align="center">
<img src="docs/assets/logo.png" width="284" alt="AccessiMind OS">

# AccessiMind OS

**A Debian desktop you can navigate by ear and keyboard.**

English · [Türkçe](README.tr.md) · [Project page](https://sarperarikan.github.io/AccessiMind-OS/) · [Releases](https://github.com/sarperarikan/AccessiMind-OS/releases) · [Report an issue](https://github.com/sarperarikan/AccessiMind-OS/issues/new)

</div>

## AccessiMind OS 1.7.6 · Notification center and keyboard shortcuts

[Türkçe sesli ekran kayıtları](https://sarperarikan.github.io/AccessiMind-OS/tr.html#demos) · [English narrated demos](https://sarperarikan.github.io/AccessiMind-OS/index.html#demos)

AccessiMind OS 1.7.6 includes IBM ECI voice components and eleven add-on directories.

[Downloader (get-accessimind.py)](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/get-accessimind.py) · [Packages and setup guide](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.7.6-notifications-preview) · [SHA-256](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/SHA256SUMS-1.7.6.txt)

Save the downloader in an empty folder. Run one of these commands there using Python 3.9 or newer. The tool downloads the parts, verifies SHA-256 checksums and joins the files.

- Linux ISO and live USB — `python get-accessimind.py iso`
- Windows ZIP and setup EXE — `python get-accessimind.py windows`

For setup, keep the ZIP and EXE in the same folder with their original names. For portable use, extract the ZIP to a new folder. The installer is unsigned. Keep earlier local 1.7.6 files separate. The WSL registration is separate from 1.7.5. If you already launched a local 1.7.6 build, its registration may be reused. Extracting to a new folder does not update that Linux environment. Back up your files first and check which environment opens.

- On the Linux desktop, Super (Windows key) + T focuses the taskbar and Super+B focuses the notification area. Super+Esc opens Start and Super+N opens the notification center. Native ISO installations work independently of Windows.
- Browse with the arrow keys. Press Enter to open, Shift+F10 for actions or Delete to dismiss. Tab to Focus mode or application preferences. Focus mode hides previews. Up to 100 notifications are kept for the session.
- Airplane mode controls supported wireless devices on native Linux and may require authorization. On WSL it opens Windows settings.
- Press Alt+Shift+G in the Windows panel to switch to Linux. Startup checks WSLg graphics acceleration. See the 1.7.5 section for This PC and selection announcements.

## AccessiMind OS 1.7.5 · This PC and selection announcements

These features are also included in 1.7.6.

- Open This PC from the desktop or Start menu. Check disk and USB drive names, available space and capacity. Press Shift+F10 for drive actions.
- Open Windows drives in Caja inside Linux. While connected, Linux apps can modify or delete files within your Windows permissions. Use Shift+F10 to disconnect from Linux when done.
- Tap left Alt in Caja to reach File, Edit and View. Press Ctrl+2 for list view with size and modification date.
- Use Ctrl+Arrow to move without changing the selection and Ctrl+Space to toggle an item. As you extend or shrink a range with Shift+Arrow, Reader announces the item and selection count.

## AccessiMind OS 1.7.4 · TouchWiz

Get the hybrid ISO for USB, the portable Windows ZIP or the Windows installer. The release includes a verified download and assembly tool. Windows setup needs the matching ZIP in the same folder.

[OS downloads and instructions](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.7.4-touchwiz-preview)

## AccessiMind Reader 1.1.4 · TouchWiz

Open Preferences → Settings → TouchWiz or press Insert+Shift+Alt+J. Assign 15 gestures globally or per application. Help includes a five-section guide in English and Turkish.

[Standalone Linux builds · DEB, RPM, Arch, tar.zst](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.4-touchwiz-preview) · [TouchWiz user guide](https://sarperarikan.github.io/AccessiMind-OS/TouchWiz-en.html)

## AccessiMind Reader 1.1.1

Reach Start, volume and Wi-Fi from the keyboard. Choose DEB, RPM, Arch or the portable build for x86-64 Linux.

[Download the standalone Linux preview](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.1-preview) · [1.1.1 installation guide](https://github.com/sarperarikan/AccessiMind-OS/blob/1dfab34637e1000c92963e4c1640d4df5f845b9a/src/reader-standalone/README.md)

## [Release notes · AccessiMind Reader 1.1.0](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/reader-v1.1.0-preview)

**Linux patch · Preview** · Manual update for compatible AccessiMind OS systems. The Windows panel updater does not install this patch.

Check the volume without leaving a document. Press Insert + Shift + Alt + T, move to Sound with the arrow keys, then press Escape to return.

PCManFM-Qt now announces selected files when the tab also reports focus. Nemo avoids calling a focused file icon invisible.

[All changes and shortcuts](https://sarperarikan.github.io/AccessiMind-OS/#release-notes) · [Installation and removal](src/aos/reader/desktop11/README.md)

## The Linux accessibility ecosystem

[Debian](https://www.debian.org/) supplies the packages and [Linux](https://www.kernel.org/) runs the system. The [MATE](https://mate-desktop.org/) desktop and applications share controls and focus through [AT-SPI](https://gitlab.gnome.org/GNOME/at-spi2-core). [Linda](https://github.com/getlinda/linda) brings [NVDA](https://github.com/nvaccess/nvda), developed by [NV Access](https://www.nvaccess.org/) and contributors, to [Linux](https://www.kernel.org/). AccessiMind adds bilingual guidance and keyboard navigation for the desktop.

Try the live desktop from USB or open it inside Windows. AccessiMind Reader, a pointer-following magnifier and contrast controls are available from Start → Accessibility. English and Turkish are supported.

[Listen to the English startup announcement](https://sarperarikan.github.io/AccessiMind-OS/#listen)

| Edition | What you need |
| --- | --- |
| [Windows 1.5](#windows) | Windows 10 build 19044 or later, Intel or AMD x64, virtualization, WSL 2 and WSLg. Reserve at least 22 GiB for Linux after extraction. |
| [USB 1.4 TTS](#usb) | Intel or AMD x64, BIOS or UEFI. Secure Boot is not supported. |

> **[Source coverage](https://github.com/sarperarikan/AccessiMind-OS/blob/main/notices/nix-sources.md)** — This preview does not include all Nix dependency sources. Third-party redistribution conditions have not all been verified.

## From NVDA to a Linux desktop

AccessiMind Reader builds on [Linda](https://github.com/getlinda/linda), a Linux port of the NVDA screen reader developed by NV Access and contributors. AccessiMind adds Turkish interface strings and commands for panels and frames. Speech uses eSpeak NG. This independent adaptation does not imply NV Access endorsement or compatibility with every Windows add-on. [Reader provenance](notices/reader/PROVENANCE.txt)

Try a task without a mouse. Press F6 to reach the notification area and move right to Wi-Fi. Use Super to open Start, then explore Accessibility. Open LibreOffice to write, browse software in the store or choose an AI provider in OpenDive.

[Listen to the 44-second desktop tour and follow the keys](https://sarperarikan.github.io/AccessiMind-OS/#tours)

## Automatic Windows panel updates

Already using 1.5? Close the panel. Save the matching patch inside the folder containing AccessiMindOS.exe and run the patch once. Reopen AccessiMindOS.exe. [Get the patch](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.5.2)

Starting with 1.5.2, the panel checks GitHub on launch, verifies the release signature and applies newer compatible patches when you close it. Check manually with Alt+M → Help → Check for updates. Preview updates are included. Your Linux disk, settings and USB image stay unchanged.

## Object navigation and IBM TTS

In the 1.5.2 Windows panel, press Insert+Ctrl+Shift+Space in Linux to enable Enhanced Object Navigation. Use arrows to explore the object tree, B for buttons, E for edit fields and H for headings. Add Shift to move back. Press Enter to activate or Escape to leave. Insert+Ctrl+Enter lists objects in the window.

Already have a licensed IBM TTS engine in your Windows NVDA profile? The panel starts a local bridge when it detects the engine. In the Linux reader menu, open speech settings and select IBM TTS. The bridge offers English voices. Use eSpeak NG for Turkish. The IBM engine and voice files are not bundled.

[Object navigation add-on for native Linux](https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.5.2/enhancedObjectNavigation.nvda-addon)

On native Linux, extract the add-on as a ZIP to an empty ~/.config/linda/addons/enhancedObjectNavigation/ directory, then restart Reader. The IBM bridge requires the Windows panel.

<a id="download"></a>
## Download and verify

The older 1.4 and 1.5 packages exclude private add-ons, personal profiles and IBM speech data. The 1.7.4 Secure Boot preview above includes the add-ons and IBM ECI voice components.

Download [download.py](https://raw.githubusercontent.com/sarperarikan/AccessiMind-OS/main/download.py) to a new folder. For v1.5, run **one** command there with Python 3.9 or later. The helper streams the numbered parts into one file, verifies SHA-256 and does not launch the result.

| Choose | Command |
| --- | --- |
| Windows installer and its ZIP | `python download.py windows` |
| Portable ZIP only | `python download.py portable` |
| Bootable image | `python download.py iso` |
| Component sources | `python download.py sources` |

**Manual alternative.** Get every numbered part of your chosen file from [Releases](https://github.com/sarperarikan/AccessiMind-OS/releases/tag/v1.5), starting with `.001`. Join them in order using 7-Zip File Manager → File → Combine files. Compare the finished file with `SHA256SUMS.txt`. For installed mode, also download the Setup EXE. Keep the original filenames.

## Windows

1. To install, keep Setup beside the assembled ZIP and run Setup. For portable use, extract the ZIP fully into a writable local folder and run **AccessiMindOS.exe**.
2. Follow the prerequisite check. Windows may request administrator approval. If asked to restart, save your work and reopen the panel afterwards.
3. Choose the language, keyboard, network and accessibility options. Keep the folder in place after WSL registers the disk. Settings are saved beside the app. Each edition uses its own disk.
4. Use **Alt+M** to focus the panel menu. Use **Alt+Shift+G** to send keys to Linux and **Windows+Shift+G** to return to Windows.

## USB

1. Back up the USB drive. Write the assembled ISO as a disk image. Boot from the drive.
2. The boot menu is silent and defaults to Turkish after ten seconds. **Press 4 for English**, then **1** for the live desktop, **2** for installation checks or **3** for safe graphics. Speech starts after Linux initializes audio.
3. Select **Use now**. Try **Super** for Start, **F6** for desktop areas and **Insert+N** for the reader. **Super+F9** opens installation checks.
4. Save live-session files externally before restarting. Back up existing systems before installing. Do not erase a disk you want to keep. Physical installation has not been verified on all hardware.

![English live desktop and accessibility controls](docs/assets/desktop-en.jpg)

## Sources and feedback

See [component notices and sources](notices/README.md) and [project code](src/). This is an independent project based on Debian, MATE, Linda and other upstream projects. Their names and licenses remain with the respective owners.

[Report an issue](https://github.com/sarperarikan/AccessiMind-OS/issues/new) with your edition, language, steps, expected speech and actual result. Remove personal information first. [Support the project](https://buymeacoffee.com/sarperarikd?new=1).
