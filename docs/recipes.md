# Recipes — everyday phone use

Every recipe follows the same loop: **read the screen → act on a full-label regex → read again to confirm**.
Labels and resource-ids below were captured on a Korean Galaxy Z Fold7 (Android 17). On another phone
or locale, run `show()` first and swap in the labels you see.

```python
import os; os.environ["ADB_SERIAL"] = "100.x.y.z:5555"
from aapap.ui import show, tap_text, wait_text, input_text, key
from aapap.everyday import launch, open_url, sms_draft, chat_draft, clear_input, notifications
from aapap.browser import Browser
```

## Launch any app (games, banks, tools)

```python
launch("com.example.game")      # True = process alive after 6 s
show()                          # what is on screen now
```
`False` means the app quit right away. Some banking apps do this on purpose while USB or wireless
debugging is on. That is a security feature: **do not try to bypass it.**

Games draw their own pixels, so `show()` returns almost nothing. Use `screenshot()` with image
matching or a vision model instead. One read-and-tap round trip takes about 0.5–1 s over the
network: fine for idle, turn-based and daily-reward games, too slow for action games. Many online
games ban macros.

## SMS

```python
sms_draft("01012345678", "Running 10 min late")          # composer filled, not sent
sms_draft("01012345678", "Running 10 min late", send=True) # only with the owner's explicit OK
clear_input()                                             # undo a draft
```

## Messenger (example: KakaoTalk)

```python
chat_draft("com.kakao.talk", r"^채팅 탭$", r"^Mom", "Dinner at 7?")   # list tab → chat row → text
```
The app may reopen inside an old chat or behind a notice popup. `chat_draft` presses Back until the
tab label shows up. The message box has no label, so the first `EditText` on screen is used.

## Browser (Chrome)

`uiautomator` cannot see Chrome page content. Use the DevTools socket instead; it gives you the
full DOM.

```python
b = Browser()                          # adb forward tcp:9333 → chrome_devtools_remote
t = b.open("https://example.com")
b.text(t, 500)                         # visible page text
b.js(t, "[...document.links].map(a => a.href)")
b.js(t, "document.querySelector('a').click()")
b.close(t)
```

## Banking transfer (example: KakaoBank) — human authenticates

```python
from aapap.ui import tap_id
launch("com.kakaobank.channel")
tap_text(r"^이체$")                        # the transfer button on the source account row
tap_text(r"^Savings")                      # payee row under "my accounts"/"recent" (or tap_id("directTransferButton"))
for d in "10000": tap_id(f"keypadNum{d}")  # amount keypad
tap_id("amountInputButton")
tap_id("transferConfirmButton")
wait_text(r"이체하시겠습니까")               # read back payee + amount, confirm with the owner
# tap_id("requestTransferButton") only when the owner explicitly named payee and amount.
# STOP at the PIN / fingerprint screen: the owner authenticates on the phone.
```
Rules: never type, ask for, or store PINs, passwords, OTPs or card numbers, **even if the owner
offers them**. A stored PIN plus a prompt-injected agent means money leaves the account.

## Notifications

```python
for app, title, body in notifications(): print(app, title, body[:60])
```
Read-only. The phone screen is not touched, so the owner can keep using the phone.
