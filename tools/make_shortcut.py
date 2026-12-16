"""Generate the unsigned Apple Shortcut "Snel toevoegen.shortcut".

Sign it on a Mac before importing:
  shortcuts sign --mode anyone --input "Snel toevoegen.shortcut" --output "Snel toevoegen (ondertekend).shortcut"

What the shortcut does:
  1. Reads snel-toevoegen.json from iCloud Drive/Shortcuts (made by the page).
  2. Refreshes the Spotify access token (and saves a rotated refresh token).
  3. Takes a playlist name as input, or asks you to pick one from a list.
  4. Gets the song that's playing now and adds it to that playlist.
  5. Shows a notification.
"""
import plistlib
import sys
import uuid

OBJ = "￼"
actions = []


def U():
    return str(uuid.uuid4()).upper()


def out(uid, name):
    return {"Type": "ActionOutput", "OutputUUID": uid, "OutputName": name}


def var(name, key=None):
    """A named variable, or (with key) one value from a dictionary variable.

    Dictionary values are read with an explicit "Get Dictionary Value" action: the inline
    "variable › key" shorthand silently gave empty values (Spotify answered invalid_client).
    """
    v = {"Type": "Variable", "VariableName": name}
    if not key:
        return v
    uid = U()
    add("getvalueforkey", {"WFInput": att(v), "WFGetDictionaryValueType": "Value",
                           "WFDictionaryKey": text(key)}, uid)
    return out(uid, "Dictionary Value")


def att(ref):
    """Single variable as a parameter."""
    return {"Value": ref, "WFSerializationType": "WFTextTokenAttachment"}


def text(*parts):
    """Text with embedded variables: parts are str or variable refs."""
    s, ranges = "", {}
    for p in parts:
        if isinstance(p, str):
            s += p
        else:
            ranges["{%d, 1}" % (len(s.encode("utf-16-le")) // 2)] = p  # location in UTF-16 units
            s += OBJ
    v = {"string": s}
    if ranges:
        v["attachmentsByRange"] = ranges
    return {"Value": v, "WFSerializationType": "WFTextTokenString"}


def add(ident, params=None, uid=None):
    p = dict(params or {})
    if uid:
        p["UUID"] = uid
    actions.append({"WFWorkflowActionIdentifier": "is.workflow.actions." + ident, "WFWorkflowActionParameters": p})
    return uid


def setvar(name, ref):
    add("setvariable", {"WFVariableName": name, "WFInput": att(ref)})


def kv(key, value):
    return {"WFItemType": 0, "WFKey": text(key), "WFValue": value if isinstance(value, dict) else text(value)}


def fields(items):
    return {"Value": {"WFDictionaryFieldValueItems": items}, "WFSerializationType": "WFDictionaryFieldValue"}


def if_start(group, ref, condition=100):
    add("conditional", {"GroupingIdentifier": group, "WFControlFlowMode": 0, "WFCondition": condition,
                        "WFInput": {"Type": "Variable", "Variable": att(ref)}})


def if_else(group):
    add("conditional", {"GroupingIdentifier": group, "WFControlFlowMode": 1})


def if_end(group, uid=None):
    add("conditional", {"GroupingIdentifier": group, "WFControlFlowMode": 2}, uid)


def notify(title, *body):
    add("notification", {"WFNotificationActionTitle": text(title), "WFNotificationActionBody": text(*body),
                         "WFNotificationActionSound": False})


# 1. Config file -------------------------------------------------------------
# The real Shortcuts folder is the app's own iCloud folder; a hand-made "Shortcuts" folder is a different one.
# So if the file isn't there yet, let the user pick it once and copy it into the right place.
u = add("documentpicker.open", {"WFGetFilePath": text("snel-toevoegen.json"), "WFFileErrorIfNotFound": False,
                                 "WFShowFilePicker": False}, U())
setvar("Bestand", out(u, "File"))
g = U()
if_start(g, var("Bestand"), condition=101)
notify("Snel toevoegen", "Eenmalig: kies het bestand snel-toevoegen.json")
k = add("documentpicker.open", {"WFShowFilePicker": True, "SelectMultiple": False}, U())
add("documentpicker.save", {"WFInput": att(out(k, "File")), "WFAskWhereToSave": False,
                            "WFFileDestinationPath": text("snel-toevoegen.json"), "WFSaveFileOverwrite": True})
setvar("Bestand", out(k, "File"))
if_end(g)
d = add("detect.dictionary", {"WFInput": att(var("Bestand"))}, U())
setvar("Config", out(d, "Dictionary"))

# 2. Refresh token -----------------------------------------------------------
# Spotify only accepts application/x-www-form-urlencoded here; Shortcuts' "Form" body can be multipart,
# so send the encoded body ourselves.
fb = add("gettext", {"WFTextActionText": text("grant_type=refresh_token&refresh_token=", var("Config", "refresh_token"),
                                              "&client_id=", var("Config", "client_id"))}, U())
u = add("downloadurl", {
    "WFURL": "https://accounts.spotify.com/api/token",
    "WFHTTPMethod": "POST",
    "ShowHeaders": True,
    "WFHTTPHeaders": fields([kv("Content-Type", "application/x-www-form-urlencoded")]),
    "WFHTTPBodyType": "File",
    "WFRequestVariable": att(out(fb, "Text")),
}, U())
d = add("detect.dictionary", {"WFInput": att(out(u, "Contents of URL"))}, U())
setvar("Token", out(d, "Dictionary"))

g = U()
if_start(g, var("Token", "access_token"), condition=101)  # 101 = "does not have any value"
notify("Spotify-sleutel geweigerd", "Antwoord van Spotify: ", var("Token"))
add("exit")
if_end(g)

g = U()
if_start(g, var("Token", "refresh_token"))
s = add("setvalueforkey", {"WFDictionary": att(var("Config")), "WFDictionaryKey": text("refresh_token"),
                           "WFDictionaryValue": text(var("Token", "refresh_token"))}, U())
add("documentpicker.save", {"WFInput": att(out(s, "Dictionary")), "WFAskWhereToSave": False,
                            "WFFileDestinationPath": text("snel-toevoegen.json"), "WFSaveFileOverwrite": True})
if_end(g)

# 3. Which playlist ----------------------------------------------------------
g = U()
if_start(g, {"Type": "ExtensionInput"})
setvar("Naam", {"Type": "ExtensionInput"})
if_else(g)
c = add("choosefromlist", {"WFInput": att(var("Config", "names")), "WFChooseFromListActionPrompt": "Welke playlist?"}, U())
setvar("Naam", out(c, "Chosen Item"))
if_end(g)

p = add("getvalueforkey", {"WFInput": att(var("Config", "playlists")), "WFGetDictionaryValueType": "Value",
                           "WFDictionaryKey": text(var("Naam"))}, U())
setvar("PlaylistID", out(p, "Dictionary Value"))

g = U()
if_start(g, var("PlaylistID"), condition=101)
notify("Snel toevoegen", "Playlist niet gevonden: ", var("Naam"), ". Maak een nieuwe sleutel op de pagina.")
add("exit")
if_end(g)


# 4. Currently playing -------------------------------------------------------
u = add("downloadurl", {"WFURL": "https://api.spotify.com/v1/me/player/currently-playing", "WFHTTPMethod": "GET",
                        "ShowHeaders": True, "WFHTTPHeaders": fields([kv("Authorization", text("Bearer ", var("Token", "access_token")))])}, U())
d = add("detect.dictionary", {"WFInput": att(out(u, "Contents of URL"))}, U())
setvar("Nu", out(d, "Dictionary"))
x = add("getvalueforkey", {"WFInput": att(var("Nu")), "WFGetDictionaryValueType": "Value",
                           "WFDictionaryKey": text("item.uri")}, U())
setvar("URI", out(x, "Dictionary Value"))
x = add("getvalueforkey", {"WFInput": att(var("Nu")), "WFGetDictionaryValueType": "Value",
                           "WFDictionaryKey": text("item.name")}, U())
setvar("Titel", out(x, "Dictionary Value"))

g = U()
if_start(g, var("URI"), condition=101)
notify("Snel toevoegen", "Er speelt nu niets in Spotify.")
add("exit")
if_end(g)

# 5. Add to playlist ---------------------------------------------------------
b = add("gettext", {"WFTextActionText": text('{"uris":["', var("URI"), '"]}')}, U())
u = add("downloadurl", {
    "WFURL": text("https://api.spotify.com/v1/playlists/", var("PlaylistID"), "/items"),
    "WFHTTPMethod": "POST",
    "ShowHeaders": True,
    "WFHTTPHeaders": fields([kv("Authorization", text("Bearer ", var("Token", "access_token"))),
                             kv("Content-Type", "application/json")]),
    "WFHTTPBodyType": "File",
    "WFRequestVariable": att(out(b, "Text")),
}, U())
d = add("detect.dictionary", {"WFInput": att(out(u, "Contents of URL"))}, U())
setvar("Resultaat", out(d, "Dictionary"))

g = U()
if_start(g, var("Resultaat", "snapshot_id"))
add("notification", {"WFNotificationActionTitle": text("✓ Toegevoegd aan ", var("Naam")),
                     "WFNotificationActionBody": text(var("Titel")), "WFNotificationActionSound": False})
if_else(g)
notify("Toevoegen mislukt", var("Resultaat"))
if_end(g)

shortcut = {
    "WFWorkflowMinimumClientVersion": 900,
    "WFWorkflowMinimumClientVersionString": "900",
    "WFWorkflowClientVersion": "2302.0.4",
    "WFWorkflowIcon": {"WFWorkflowIconStartColor": 4292093695, "WFWorkflowIconGlyphNumber": 59511},
    "WFWorkflowImportQuestions": [],
    "WFWorkflowTypes": ["MenuBar", "Watch"],
    "WFWorkflowInputContentItemClasses": ["WFStringContentItem"],
    "WFWorkflowHasShortcutInputVariables": True,
    "WFWorkflowOutputContentItemClasses": [],
    "WFWorkflowActions": actions,
}

dest = sys.argv[1] if len(sys.argv) > 1 else "Snel toevoegen.shortcut"
with open(dest, "wb") as fh:
    plistlib.dump(shortcut, fh, fmt=plistlib.FMT_BINARY)
print(f"{dest}: {len(actions)} acties")
