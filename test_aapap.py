"""Offline self-check of the parsers (no phone needed): python test_aapap.py"""
from aapap.ui import nodes
from aapap.apps import parse_last_used, parse_sizes as disk_sizes
from aapap.adbx import parse_sizes
import xml.etree.ElementTree as ET
from aapap.folders import rows

xml = '''<hierarchy><node text="OK" content-desc="" resource-id="a:id/ok" bounds="[0,0][100,50]">
<node text="" content-desc="" bounds="[0,0][1,1]"/></node></hierarchy>'''
assert nodes(xml) == [("OK", "", "a:id/ok", (50, 25), (0, 0, 100, 50))]

us = ('package=a.b totalTimeUsed="00:00" lastTimeUsed="1970-01-01 09:00:00" x\n'
      'package=a.b totalTimeUsed="01:00" lastTimeUsed="2026-11-02 10:00:00" x\n'
      'package=c.d totalTimeUsed="00:00" lastTimeUsed="2025-01-01 00:00:00" x\n')
assert parse_last_used(us) == {"a.b": "2026-11-02 10:00:00", "c.d": "2025-01-01 00:00:00"}

ds = 'Package Names: ["a.b","c.d"]\nApp Sizes: [10,20]\nApp Data Sizes: [1,2]\nCache Sizes: [0,5]\n'
assert disk_sizes(ds) == {"a.b": 11, "c.d": 27}

assert parse_sizes("12|DCIM/a b.mp4\n7|x|y.jpg\njunk") == {"DCIM/a b.mp4": 12, "x|y.jpg": 7}

picker = ET.fromstring('''<h><node resource-id="p:id/title" text="Maps" bounds="[0,100][500,160]"/>
<node checkable="true" checked="true" bounds="[900,110][960,150]"/>
<node resource-id="p:id/title" text="Mail" bounds="[0,300][500,360]"/>
<node checkable="true" checked="false" bounds="[900,310][960,350]"/></h>''')
assert [(t, c) for t, c, _ in rows(picker)] == [("Maps", True), ("Mail", False)]
from aapap.everyday import parse_notifications
nd = "Notification List:\n  NotificationRecord(0x1: pkg=com.x.chat user=0\n    android.title=String (Mom)\n    android.text=String (dinner?)\n  NotificationRecord(0x2: pkg=com.x.chat\n    android.title=String (Mom)\n    android.text=String (dinner?)\n"
assert parse_notifications(nd) == [("com.x.chat", "Mom", "dinner?")], parse_notifications(nd)
print("all checks passed")
