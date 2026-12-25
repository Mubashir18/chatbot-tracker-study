#!/usr/bin/env python3
"""For a service whose security check does not pass in the empty Chrome of record.py.

    python record_opera.py SERVICE

Uses the person's own Opera (existing profile and login). It waits until the person has closed Opera,
starts it on the Wi-Fi route (country must be RU), opens ONE new tab and records only that tab; other
tabs are not attached, read or listed. The shared link is opened in a separate private context.
The person passes the security check, chats, and presses save. Written in run_log.csv.
"""
import asyncio, os, subprocess, sys, threading, time, urllib.request, json
sys.dont_write_bytecode = True
import websockets
import record as R
M = R.M
OPERA = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "Opera", "opera.exe")
PORT = 19333


def opera_count():
    r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq opera.exe", "/NH", "/FO", "CSV"], capture_output=True, text=True, creationflags=0x08000000)
    return r.stdout.lower().count("opera.exe")


class Browser:
    """One Opera process shared by both recordings."""
    url, extra = None, []

    @classmethod
    async def open(cls, port):
        if cls.url:
            return
        subprocess.Popen([OPERA, f"--remote-debugging-port={PORT}", f"--proxy-server=http://127.0.0.1:{port}", "--disable-quic",
                          "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--disable-features=Translate", *cls.extra], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        get = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for _ in range(60):
            await asyncio.sleep(0.5)
            try:
                cls.url = json.loads(await asyncio.to_thread(lambda: get.open(f"http://127.0.0.1:{PORT}/json/version", timeout=2).read()))["webSocketDebuggerUrl"]
                return
            except (OSError, ValueError, KeyError):
                pass
        raise RuntimeError("Opera did not open its recording interface")


class TabRecorder(R.Recorder):
    """Records one new tab of the running Opera and nothing else."""
    private = False

    async def start(self):
        await Browser.open(self.port)
        self.sock = await websockets.connect(Browser.url, max_size=None, ping_interval=None)
        self.reader = asyncio.create_task(self.read())
        self.version = "Opera (" + (await self.call("Browser.getVersion"))["product"] + ")"
        extra = {}
        if self.private:
            self.ctx = (await self.call("Target.createBrowserContext"))["browserContextId"]
            extra = {"browserContextId": self.ctx}
        self.tab = (await self.call("Target.createTarget", url="about:blank", newWindow=True, **extra))["targetId"]
        self.page = (await self.call("Target.attachToTarget", targetId=self.tab, flatten=True))["sessionId"]
        for _ in range(50):
            if self.targets.get(self.page, {}).get("ready"):
                break
            await asyncio.sleep(0.1)

        class Alive:
            poll = staticmethod(lambda: None)  # the reader ends when Opera closes
        self.proc = Alive

    async def tabs(self):
        return [(await self.call("Target.getTargetInfo", targetId=self.tab))["targetInfo"]]

    async def stop(self):
        if self.tasks:
            await asyncio.wait(list(self.tasks), timeout=5)
        self.last_title = ""
        try:
            self.last_title = (await self.tabs())[0]["title"]
            await self.call("Target.closeTarget", targetId=self.tab)
            if self.private:
                await self.call("Target.disposeBrowserContext", browserContextId=self.ctx)
        except Exception:
            pass
        TabRecorder.last = self
        self.reader.cancel()
        await self.sock.close()
        return self.entries()


class PrivateTab(TabRecorder):
    private = True


class OperaPanel(R.Panel):
    def build(self):
        super().build()
        self.adb = self.tk.BooleanVar(value=False)
        self.tk.Checkbutton(self.form, text="Opera ka VPN, ad blocker, tracker blocker band hain", variable=self.adb).pack(anchor="w", before=self.btn)
        self.over = threading.Event()

    def page_end(self):
        for c in self.form.winfo_children():
            c.destroy()
        self.label("Kaam khatam, shukriya!", True)
        self.label("Ab yeh button dabayein. Opera band ho kar hamesha ki tarah (VPN par) dobara khul jayega:")
        self.tk.Button(self.form, text="OPERA WAPAS NORMAL KARO", bg="#0a5", fg="white", font=("Segoe UI", 11, "bold"), command=self.over.set).pack(fill="x", pady=12)

    def share_mode(self, consent):
        super().share_mode(consent)
        self.label("Agar security check aaye to nayi window mein box par click karein.")

    def poll(self):
        if getattr(self, "want_end", False):
            self.want_end = False
            self.page_end()
        super().poll()


def main():
    svc = sys.argv[1].upper()
    p = OperaPanel(svc, "free")
    say = lambda t: p.q.put(("status", t))

    async def after():
        """The route must stay open while Opera uses it; the person decides when to close it."""
        if p.result.get("cancelled") or not Browser.url:
            end = time.time() + 1800
            while await asyncio.to_thread(opera_count) and time.time() < end:
                await asyncio.sleep(2)
            return
        say("Sab save ho gaya.")
        p.want_end = True
        while not p.over.is_set() and await asyncio.to_thread(opera_count):
            await asyncio.sleep(0.5)
        if p.over.is_set():
            async with websockets.connect(Browser.url, max_size=None) as s:
                await s.send(json.dumps({"id": 1, "method": "Browser.close"}))
                await asyncio.sleep(3)
            for _ in range(20):
                if not await asyncio.to_thread(opera_count):
                    subprocess.Popen([OPERA], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    print("Opera restarted normally")
                    return
                await asyncio.sleep(1)
            print("Opera is still closing; the person should reopen it")

    def note():
        t = getattr(TabRecorder, "last", None)
        stuck = t and t.private and t.last_title.lower().startswith("just a moment")
        return ("recorded in one tab of the user's own Opera (existing profile and login) because the security check did not pass in the empty Chrome; "
                f"ad and tracker blocker off: {'yes' if p.adb.get() else 'not confirmed'}" + ("; I2 IS NOT USABLE: it stopped at the security check" if stuck else ""))

    async def job():
        quiet = 0
        while quiet < 2:
            n = await asyncio.to_thread(opera_count)
            quiet = 0 if n else quiet + 1
            say("Pehle Opera poori tarah band karein (Opera menu > Exit). Main use khud dobara kholunga." if n else "Opera khul raha hai...")
            if p.done.is_set():
                return print("STOPPED: the window was closed. Nothing saved.")
            await asyncio.sleep(1)
        await R.chat_job(p, svc, rec=TabRecorder, share_rec=PrivateTab, note=note, after=after)

    def run():
        try:
            asyncio.run(job())
        except Exception as x:
            print(f"ERROR {type(x).__name__}: {x if isinstance(x, RuntimeError) else ''} at line {x.__traceback__.tb_lineno}")
        p.q.put(("end", 1))
    t = threading.Thread(target=run)
    t.start()
    p.w.mainloop()
    t.join()


if __name__ == "__main__":
    sys.stdout.reconfigure(line_buffering=True)
    main()
