"""AccessiMind Reader desktop navigation for the Linux globalPlugins package."""

from collections import deque
from time import monotonic

import api
import globalPluginHandler
import gui
import languageHandler
import ui
import wx
from linuxPlatform import displayServer, ownGui, sessionLock, x11Windows
from linuxPlatform.atspi import client as atspi, handler
from scriptHandler import script


def _tr(tr, en):
	return tr if (languageHandler.getLanguage() or "").lower().startswith("tr") else en


_FRAMES = {"frame", "window", "dialog", "alert", "file chooser"}
_CONTAINERS = _FRAMES | {
	"panel", "filler", "root pane", "layered pane", "tool bar", "grouping",
	"menu bar", "popup menu", "split pane", "embedded", "desktop frame", "applet", "section", "group",
}
_MENUS = {"menu", "menu item", "check menu item", "radio menu item"}
_BUTTONS = {"push button", "button", "toggle button", "push button menu"}
_PANEL_APPS = {"mate-panel", "xfce4-panel", "gnome-panel", "lxpanel"}
_FAILED = _tr("Öğeye erişilemedi. Listeyi yeniden açın.", "Item unavailable. Reopen the list.")


def _items(c, frames):
	"""Yield one result or None per step, keeping libatspi on its owning thread."""
	apps = c.children(c.desktop(), 96)
	panels = []
	active = []
	for app in apps:
		yield None
		try:
			app_name = c.name(app)
			panel = app_name.casefold() in _PANEL_APPS
			if frames and app_name.casefold() == "marco":
				continue
			for node in c.children(app, 32):
				yield None
				try:
					role = c.role(node)
					if frames and role in _FRAMES:
						states = c.states(node)
						if ("visible" in states or "iconified" in states) and "defunct" not in states:
							title = c.name(node)
							if not (panel and role in {"frame", "window"}) and not (
								app_name.casefold() == "caja" and title in {"Desktop", "Masaüstü"}
							):
								yield (node, role, title or app_name)
					elif not frames and panel:
						panels.append(node)
					elif not frames and role in _CONTAINERS and "active" in c.states(node):
						active.append(node)
				except atspi.NodeGone:
					continue
		except atspi.NodeGone:
			continue
	if frames:
		return
	queue = deque((n, True, "") for n in panels)
	queue.extend((n, False, "") for n in active)
	seen = set()
	while queue and len(seen) < 256:
		node, panel, context = queue.popleft()
		if node in seen:
			continue
		seen.add(node)
		yield None
		try:
			role = c.role(node)
			# Never query text, values, or names of edit / password controls.
			if role not in _CONTAINERS | _MENUS | _BUTTONS:
				continue
			if role in _BUTTONS and not panel:
				continue
			states = c.states(node)
			if "defunct" in states:
				continue
			if role in _FRAMES:
				context = c.name(node).strip()
			action = role in _MENUS or (panel and role in _BUTTONS)
			if "showing" in states and (action or role in {"menu bar", "panel", "tool bar", "applet"}):
				name = c.name(node).strip()
				if not name and action:
					name = c.description(node).strip()
				if name:
					yield (node, role, name, context)
					if not action:
						context = name
			if role in _CONTAINERS:
				queue.extend((n, panel, context) for n in c.children(node, 40))
		except atspi.NodeGone:
			continue


def _raise_frame(c, node, title):
	"""Ask the X11 window manager to present exactly one matching application window."""
	if displayServer.isWayland() or not title:
		return False
	from Xlib import X, Xatom, display, protocol

	connection = display.Display()
	try:
		root = connection.screen().root
		prop = root.get_full_property(connection.intern_atom("_NET_CLIENT_LIST"), Xatom.WINDOW)
		if prop is None:
			return False
		pid = c.processID(node)
		matches = [w for w in prop.value if pid and x11Windows.processID(w) == pid and x11Windows.title(w) == title]
		if len(matches) != 1:
			return False
		event = protocol.event.ClientMessage(
			window=matches[0], client_type=connection.intern_atom("_NET_ACTIVE_WINDOW"),
			data=(32, [2, X.CurrentTime, 0, 0, 0]),
		)
		root.send_event(event, event_mask=X.SubstructureRedirectMask | X.SubstructureNotifyMask)
		connection.flush()
		return matches[0]
	finally:
		connection.close()


def _check_window(item, target):
	if not sessionLock.isLocked() and x11Windows.activeWindow() != target:
		_activate(item, request_window=False)


def _activate(item, request_window=True):
	if sessionLock.isLocked():
		return
	node, role, name = item[:3]
	c = atspi.client
	try:
		if c.role(node) != role or "defunct" in c.states(node):
			ui.message(_FAILED)
			return
		if role in _FRAMES and request_window:
			try:
				target = _raise_frame(c, node, c.name(node))
				if target:
					wx.CallLater(300, _check_window, item, target)
					return
			except Exception:
				pass  # X may have disconnected. AT-SPI can still move focus.
		interfaces = c.interfaces(node)
		if role in _MENUS | _BUTTONS:
			if "showing" not in c.states(node) or (c.name(node).strip() or c.description(node).strip()) != name:
				ui.message(_FAILED)
				return
			if "Action" in interfaces and c.doAction(node, 0):
				return
		if "Component" in interfaces and c.grabFocus(node):
			return
		if api.setNavigatorObject(handler.getObject(node)):
			ui.message(_tr("İnceleme imleci taşındı", "Navigator moved"))
			return
	except atspi.NodeGone:
		pass
	ui.message(_FAILED)


def _label(i, item):
	_, role, name, *extra = item
	if role in _FRAMES:
		kind = _tr("Pencere", "Frame")
	elif role in _MENUS or role == "menu bar":
		kind = _tr("Menü", "Menu")
	elif role == "tool bar":
		kind = _tr("Araç çubuğu", "Toolbar")
	elif role in _BUTTONS:
		kind = _tr("Düğme", "Button")
	else:
		kind = "Panel"
	if extra and extra[0] and extra[0] != name:
		context = extra[0]
		if _tr(True, False):
			context = {"Top Panel": "Üst panel", "Bottom Panel": "Alt panel"}.get(context, context)
		name = f"{name} — {context}"
	return f"{i}. {kind} {' '.join(name.split())[:160]}"


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	@script(description=_tr("Eklentileri yönet", "Manage add-ons"),
		category="AccessiMind Reader", gesture="kb:NVDA+alt+a")
	def script_addons(self, gesture):
		def show():
			import globalVars
			if self._closed or sessionLock.isLocked() or globalVars.appArgs.secure or globalVars.appArgs.disableAddons:
				return
			gui.mainFrame.onAddonStoreCommand(None)
		ownGui.whenNvdaKeysReleased(show)

	_busy = False
	_closed = False
	_dialog = None

	@script(description=_tr("Panelleri ve menüleri listele", "List panels and menus"),
		category="AccessiMind Reader", gesture="kb:NVDA+alt+p")
	def script_panels(self, gesture):
		self._start(False)

	@script(description=_tr("Pencereleri listele", "List window frames"),
		category="AccessiMind Reader", gesture="kb:NVDA+alt+f")
	def script_frames(self, gesture):
		self._start(True)

	def _start(self, frames):
		if self._busy or self._closed or sessionLock.isLocked():
			return
		self._busy = True
		ui.message(_tr("Liste hazırlanıyor", "Preparing list"))
		ownGui.whenNvdaKeysReleased(lambda: self._step(frames, _items(atspi.client, frames), []))

	def _step(self, frames, iterator, items):
		if self._closed or sessionLock.isLocked():
			self._busy = False
			return
		finish = monotonic() + 0.015
		try:
			for item in iterator:
				if item:
					items.append(item)
				if monotonic() >= finish:
					wx.CallLater(5, self._step, frames, iterator, items)
					return
			if not items:
				ui.message(_tr("Öğe bulunamadı.", "No items found."))
			else:
				if not frames:
					items.sort(key=lambda item: item[1] not in _MENUS | _BUTTONS)
				self._choose(frames, items)
		except Exception:
			ui.message(_FAILED)
		self._busy = False

	def _choose(self, frames, items):
		title = _tr("Pencereler", "Window frames") if frames else _tr("Paneller ve menüler", "Panels and menus")
		gui.mainFrame.prePopup()
		try:
			self._dialog = wx.SingleChoiceDialog(
				gui.mainFrame, _tr("Bir öğe seçip Enter'a basın.", "Select an item and press Enter."),
				title, [_label(i, item) for i, item in enumerate(items, 1)],
			)
			self._dialog.SetSelection(0)
			wx.CallAfter(self._focus_list)
			if self._dialog.ShowModal() == wx.ID_OK:
				item = items[self._dialog.GetSelection()]
				wx.CallLater(100, lambda: not self._closed and _activate(item))
		finally:
			if self._dialog:
				self._dialog.Destroy()
				self._dialog = None
			gui.mainFrame.postPopup()

	def _focus_list(self):
		if self._dialog and self._dialog.IsShown():
			self._dialog.Raise()
			for child in self._dialog.GetChildren():
				if isinstance(child, wx.ListBox):
					child.SetFocus()
					break

	def terminate(self):
		self._closed = True
		if self._dialog and self._dialog.IsModal():
			self._dialog.EndModal(wx.ID_CANCEL)
		super().terminate()
