# SPDX-License-Identifier: GPL-2.0-or-later
import controlTypes

roles = {
    "tree":"TREEVIEW", "treeItem":"TREEVIEWITEM", "row":"TABLEROW",
    "cell":"TABLECELL TABLECOLUMNHEADER TABLEROWHEADER",
    "frame":"FRAME INTERNALFRAME TEXTFRAME","separator":"SEPARATOR",
    "quote":"BLOCKQUOTE","embedded":"EMBEDDEDOBJECT",
    "b": "BUTTON TOGGLEBUTTON MENUBUTTON", "k": "LINK", "h": "HEADING",
    "e": "EDITABLETEXT", "x": "CHECKBOX", "r": "RADIOBUTTON", "c": "COMBOBOX",
    "l": "LIST", "i": "LISTITEM", "t": "TABLE", "g": "GRAPHIC", "d": "LANDMARK",
    "p": "PARAGRAPH STATICTEXT", "q": "TAB TABCONTROL", "o": "TOOLBAR",
    "m": "MENUBAR MENUITEM POPUPMENU CHECKMENUITEM RADIOMENUITEM",
    "f": "BUTTON TOGGLEBUTTON CHECKBOX RADIOBUTTON COMBOBOX EDITABLETEXT",
}


def allowed(obj):
    states = obj.states
    return not any(s in states for s in (
        controlTypes.State.INVISIBLE, controlTypes.State.PROTECTED, controlTypes.State.DEFUNCT))


def lineage(obj, root):
    path = []
    while obj is not None and len(path) < 128:
        if not allowed(obj):
            return []
        path.append(obj)
        if obj == root:
            return path[::-1]
        obj = obj.parent
    return []


def traverse(path, reverse):
    # An explicit stack confines traversal to this window, even with broken parent links.
    while path:
        if reverse:
            if len(path) == 1:
                break
            node = path.pop().previous
            while node is not None:
                path.append(node)
                if len(path) == 128 or not allowed(node):
                    break
                node = node.lastChild
        else:
            node = path[-1]
            child = node.firstChild if len(path) < 128 and allowed(node) else None
            while child is None and len(path) > 1:
                child = path.pop().next
            if child is None:
                break
            path.append(child)
        if len(path) > 1:
            yield path[-1]


def matches(obj, key):
    if not allowed(obj):
        return False
    if key in ("visited","unvisited"):
        return obj.role.name == "LINK" and (controlTypes.State.VISITED in obj.states) == (key == "visited")
    if key in roles:
        return obj.role.name in roles[key].split()
    if key.isdigit():
        return obj.role.name == "HEADING" and str(obj.positionInfo.get("level")) == key
    return obj.presentationType == obj.presType_content or obj.isFocusable
