# Using AccessiMind Reader

[Türkçe](usage-tr.md)

This guide covers the standalone Linux reader. No installation of AccessiMind OS or Windows is required. The reader builds on Linda, a Linux port of NVDA. Windows-specific add-ons and commands may behave differently on Linux.

## First run

1. Learn how to restart your usual screen reader. Leave automatic startup off until you have tried the new reader.
2. Open a terminal in your graphical desktop as your regular user. Run `echo "$XDG_SESSION_TYPE"`. Keyboard commands work directly on X11. For Wayland, read the keyboard section below before switching.
3. Run `accessimind-reader-preview --doctor` to check your environment. Your desktop session needs D-Bus, AT-SPI accessibility services and working audio. Test speech without starting the reader.

```sh
accessimind-reader-preview say --synth espeak --voice en-us "Hello, testing speech."
```

4. Once you hear the test, temporarily quit your usual reader to avoid overlapping voices. Run `accessimind-reader-preview`. If a welcome dialog opens, use Tab to review the options and Enter to confirm. Starting the reader can replace a running copy of Linda on the same display.
5. Press Insert+T to hear the window title. Tab to the next control and use Insert+Tab to confirm focus. Open the menu with Insert+N and close it with Escape.

## Language and speech

- Press Insert+Ctrl+G for general settings. Select English in the language list, confirm and restart the reader when prompted. For a single run, use `accessimind-reader-preview --lang en`.
- Press Insert+Ctrl+S and select eSpeak NG. Use Insert+Ctrl+V for speech settings to choose an English voice and rate. The interface language and speech voice are separate settings.
- Use Insert+Ctrl+C to save settings. The usual profile location is `~/.config/accessimind-reader-preview`.

## Keyboard navigation

If you use a different reader modifier, substitute it for Insert.

- Insert+1 turns on input help. Explore commands and press Insert+1 again to exit help.
- Insert+Alt+P lists panels and menus. Insert+Alt+F lists window frames. Use the arrows to select an item, Enter to activate or Escape to cancel.
- If you hear “Navigator moved”, keyboard focus may still be elsewhere. Check with Insert+Tab before typing. Use Alt+Tab to switch windows if needed.
- In supported web documents, Insert+Space switches between browse and focus modes. In browse mode, H moves to the next heading and Shift+H to the previous one.
- Insert+Alt+A opens add-on management. Use only trusted Linux-compatible add-ons.
- Insert+Q quits the reader. If commands are unresponsive, run `accessimind-reader-preview --quit` in the same session.

## Wayland and keyboard access

Wayland requires the separate `linda-keyd` system service to receive reader shortcuts, even when speech works. The service has access to keyboard input. Review the [access policy and installation guide](https://github.com/getlinda/linda/blob/871900ff363f213b4f618c72d37e3df3bbfb79e9/docs/wayland.md) before installing from a trusted source. Check that `systemctl is-active linda-keyd` reports `active`. If you prefer to work without the service, choose X11 if your desktop offers it.

**If applications stop receiving keystrokes, hold Backspace, Escape and Enter together.** The service releases the keyboards. Run `accessimind-reader-preview --take-keyboard` from the same Wayland session when ready to regain keyboard control. Screen Curtain does not hide your display on Wayland.

## Troubleshooting

- If the reader is silent, check the output device and mute state. Insert+S cycles speech modes. Inspect your session with `accessimind-reader-preview --session-report`.
- If only one app is silent, save your work. Start the reader first and reopen the app. A control that an app does not expose through AT-SPI may be missing from the lists.
- To troubleshoot add-ons, quit and run `accessimind-reader-preview --disable-addons`. Use `accessimind-reader-preview -c "$HOME/reader-test"` to try a separate profile without deleting existing preferences.
- After testing, run `accessimind-reader-preview --autostart-on` to start at desktop sign-in. Use `accessimind-reader-preview --autostart-off` to disable it. This setting does not cover the login screen.

When reporting issues, include your distribution and desktop versions, session type, keys pressed, expected and actual speech. Remove personal information from logs.

<!-- reader112 -->
## Reader settings and object browsing

Press Insert+Shift+Alt+S or open the Reader menu with Insert+N and choose Preferences → Settings. Select a category with the arrow keys. Tab moves to its controls. Ctrl+L returns to categories. Apply saves and keeps the dialog open. OK saves and closes it. Escape cancels unapplied changes.

Press Insert+Alt+Space to browse objects in the active window. Move with the arrow keys. B finds a button, K a link, H a heading, E an edit field, X a checkbox, T a table and M a menu item. Hold Shift to search backwards. Enter or Space activates the current object. Press Escape before typing. This mode uses the application's accessibility tree. It skips protected items and exits on window changes. Insert+Space still controls document browse mode in supported applications.

Press Insert+N, release the keys, then press Enter twice to choose Preferences → Settings. Right arrow also opens the submenu. On MATE and GNOME, the Linux desktop category applies cursor blinking and animation settings to the desktop account. Only options supported by the desktop are shown.

## Speech dictionaries, punctuation and input gestures

Press Insert+N and open Preferences. Speech dictionaries offers default, voice-specific and temporary rules. Insert+Shift+Alt+D opens the default dictionary directly. Press Ctrl+N, enter a pattern and its pronunciation, press Enter, then Ctrl+S to apply the list. Temporary rules last for this session only.

Insert+Shift+Alt+Y opens punctuation and symbol pronunciation. Ctrl+F filters the list. Tab to the symbols and replacement field. Ctrl+N adds a symbol. Set its level and preservation rule, then press Ctrl+S to save.

Insert+Shift+Alt+I opens Input Gestures. Find a command with Ctrl+F and select it in the tree. Use Add to capture a gesture or Ctrl+M to type a shortcut such as NVDA+Control+F8. Choose OK to save.

## TouchWiz Access

Select TouchWiz Access in Tools or press Insert+Shift+Alt+W. Insert+Shift+Alt+T stays assigned to the notification area. TouchWiz is built into the reader. Pointer tracking and supported touchpad commands start enabled by default. The W shortcut toggles touchpad commands independently of pointer tracking.

Select TouchWiz user guide in Help. Open Preferences > Settings > TouchWiz or press Insert+Shift+Alt+J. Choose a profile, gesture and action. Press OK to save. Application assignments override the global profile. Use default removes an assignment.

In the Windows panel, press Alt+Shift+G to transfer control to Linux. Supported Precision Touchpad contacts are forwarded only during capture. Turn off Windows NVDA TouchWiz navigation first if active. Windows+Shift+G returns control. Native Linux needs a readable multitouch pad on the active local seat. System gestures can remain active. Double-tap the top or bottom edge with two fingers for document start or end. Swipe down with four fingers to open Run.

Hold Insert+Shift+Alt and use Down or Up to select a rotor type, Right or Left to move by type and Enter to activate. On a touchpad, rotate two fingers to select a type, swipe right or left with one finger to navigate and double-tap to activate. Swipe up or down to move between fields. Swipe horizontally with three fingers to switch windows. Double-tap with three fingers to copy and triple-tap to paste. A four-finger tap opens OpenDive when installed. Windows AI services, accounts and personal gesture profiles are not imported.
