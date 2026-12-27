"""Pilote sans fenêtre un navigateur déjà installé (Chrome, Chromium ou Edge), par son protocole de débogage. Aucun module à installer.
Sert aux captures (scripts/captures.py) et à l'essai du paquet dans three.js (tests/test_glb_three.py)."""
from commun import *
import base64, secrets, shutil, socket, struct, subprocess, tempfile, time, urllib.request

CANDIDATS = [
    "/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    *[os.path.join(os.environ.get(v, ""), p) for p in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe") for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")],
]


class Page:
    """Une page dans un navigateur jetable : profil temporaire, effacé à la fermeture.

    Attributes:
        erreurs: exceptions et messages d'erreur de la console depuis l'ouverture.
    """

    def __init__(self, largeur: int, hauteur: int) -> None:
        exe = next((c for c in CANDIDATS if os.path.isabs(c) and os.path.exists(c)), None)
        if not exe:
            sys.exit("Aucun navigateur trouvé : installer Google Chrome, Chromium ou Microsoft Edge.")
        self.erreurs, self.n, self.profil = [], 0, tempfile.mkdtemp(prefix="navigateur-")
        sans_carte = ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] if sys.platform.startswith("linux") else []
        self.proc = subprocess.Popen(
            [exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profil}", "--no-first-run", "--no-default-browser-check", "--disable-extensions",
             "--disable-background-timer-throttling", "--hide-scrollbars", f"--window-size={largeur},{hauteur}", *sans_carte, "about:blank"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        f, limite = os.path.join(self.profil, "DevToolsActivePort"), time.time() + 60
        while not (os.path.exists(f) and "\n" in open(f).read()):
            if time.time() > limite:
                self.fermer()
                sys.exit("Le navigateur ne répond pas : le débogage à distance est peut-être interdit sur ce poste.")
            time.sleep(0.2)
        port = int(open(f).read().split("\n")[0])
        direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # adresse locale : jamais par le proxy de l'entreprise
        cible = next(t for t in json.load(direct.open(f"http://127.0.0.1:{port}/json/list", timeout=20)) if t["type"] == "page")
        self.s = socket.create_connection(("127.0.0.1", port), timeout=600)
        self.s.sendall(f"GET /devtools/page/{cible['id']} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Key: {base64.b64encode(secrets.token_bytes(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.tampon = b""
        while b"\r\n\r\n" not in self.tampon:
            self.tampon += self.s.recv(4096)
        entete, self.tampon = self.tampon.split(b"\r\n\r\n", 1)
        assert b" 101 " in entete.split(b"\r\n")[0], entete[:200]
        for d in ("Page", "Runtime", "Log"):
            self.appel(f"{d}.enable")
        self.appel("Emulation.setDeviceMetricsOverride", width=largeur, height=hauteur, deviceScaleFactor=1, mobile=False)

    def _lire(self, n: int) -> bytes:
        while len(self.tampon) < n:
            b = self.s.recv(1 << 20)
            if not b:
                raise ConnectionError("navigateur fermé")
            self.tampon += b
        r, self.tampon = self.tampon[:n], self.tampon[n:]
        return r

    def _message(self) -> dict:
        corps = b""
        while True:
            a, b = self._lire(2)
            n = b & 127
            n = struct.unpack(">H", self._lire(2))[0] if n == 126 else struct.unpack(">Q", self._lire(8))[0] if n == 127 else n
            q = self._lire(n)
            if a & 15 in (0, 1):
                corps += q
                if a & 128:
                    return json.loads(corps)

    def appel(self, methode: str, **p: object) -> dict:
        """envoie une commande du protocole et rend sa réponse ; note au passage les erreurs de la page"""
        self.n += 1
        d = json.dumps(dict(id=self.n, method=methode, params=p)).encode()
        n = len(d)
        self.s.sendall(b"\x81" + (bytes([128 | n]) if n < 126 else struct.pack(">BH", 254, n) if n < 65536 else struct.pack(">BQ", 255, n)) + bytes(4) + d)
        while True:
            m = self._message()
            if m.get("id") == self.n:
                if "error" in m:
                    raise RuntimeError(f"{methode} : {m['error']}")
                return m["result"]
            q = m.get("params", {})
            if m.get("method") == "Runtime.exceptionThrown":
                e = q["exceptionDetails"]
                self.erreurs.append(e.get("exception", {}).get("description") or e["text"])
            elif m.get("method") == "Runtime.consoleAPICalled" and q["type"] == "error":
                self.erreurs.append(" ".join(str(a.get("value", a.get("description", ""))) for a in q["args"]))
            elif m.get("method") == "Log.entryAdded" and q["entry"]["level"] == "error":
                self.erreurs.append(f"{q['entry']['text']} {q['entry'].get('url', '')}")

    def avant_chargement(self, js: str) -> None:
        self.appel("Page.addScriptToEvaluateOnNewDocument", source=js)

    def ouvrir(self, url: str) -> None:
        self.appel("Page.navigate", url=url)

    def evaluer(self, js: str, arg: object = None) -> object:
        """appelle la fonction JavaScript js avec arg et rend son résultat, promesse comprise"""
        r = self.appel("Runtime.evaluate", expression=f"({js})({json.dumps(arg)})", awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"].get("exception", {}).get("description") or r["exceptionDetails"]["text"])
        return r["result"].get("value")

    def attendre(self, condition: str, delai: float = 400) -> None:
        limite = time.time() + delai
        while not self.evaluer(f"() => !!({condition})"):
            if time.time() > limite:
                raise TimeoutError(f"{condition} ; {self.erreurs[:3]}")
            time.sleep(0.3)

    def capture(self, chemin: str, qualite: int = 82) -> None:
        with open(chemin, "wb") as f:
            f.write(base64.b64decode(self.appel("Page.captureScreenshot", format="jpeg", quality=qualite)["data"]))

    def fermer(self) -> None:
        try:
            self.appel("Browser.close")
        except (AttributeError, OSError, RuntimeError):
            self.proc.terminate()
        try:
            self.proc.wait(20)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        shutil.rmtree(self.profil, ignore_errors=True)

    def __enter__(self) -> "Page":
        return self

    def __exit__(self, *a: object) -> None:
        self.fermer()
