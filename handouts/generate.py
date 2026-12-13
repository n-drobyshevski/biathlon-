#!/usr/bin/env python3
"""
Generates all DÉCAFLOP forensics / stego / SAP handout files from the flags in
the environment (.env). Output -> /out (mounted) or ./dist locally.

Nothing here is committed with real flags; files are built on the Pi.

Challenges produced:
  02 stego   -> decaflop_poster.png     (PNG with an appended ZIP)
  03 exif    -> transition_shot.jpg     (flag + GPS + timestamp in EXIF)
  05 pcap    -> timing_booth.pcap       (HTTP Basic-Auth creds = flag)
  07 usb     -> referee_usb.img         (FAT16 stick, a deleted PNG holds the flag)
  08 pcap    -> phantom_signal.pcap + phantom_signal.zip (password 'infected'; rogue device
               POSTs to the SAP gateway over cleartext HTTP)
  09 sap     -> SAP_USR02_export.csv, sap_hint.txt, wordlist.txt, case_file.zip
               (crack the operator's legacy hash -> password opens the zip)
  13 sap     -> dflop_erp.sap           (SAP GUI shortcut with a saved password)
  15 sap     -> ZDFLOP_RESULT_EXPORT.abap, abap_lisezmoi.txt (hardcoded token in ABAP source)
"""
import io, os, sys, zipfile, struct, socket, hashlib, base64, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
import piexif

OUT = "/out" if os.path.isdir("/out") else os.path.join(os.path.dirname(__file__), "dist")
os.makedirs(OUT, exist_ok=True)

def flag(name, default):
    return os.environ.get(name, default)

FONT = ImageFont.load_default()

# Poster fonts: DejaVu from the toolbox image (fonts-dejavu-core); falls back
# to Pillow's built-in scalable font, then to the tiny bitmap one.
_DEJAVU = "/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf"

def _has_dejavu():
    try:
        ImageFont.truetype(_DEJAVU.format("-Bold"), 10)
        return True
    except OSError:
        return False

HAS_DEJAVU = _has_dejavu()

def plain(text):
    """Pillow's fallback font has no accents, × or em dash: fold them to ASCII."""
    if HAS_DEJAVU:
        return text
    import unicodedata
    text = text.replace("×", "x").replace("—", "-").replace("·", "-")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()

def text(d, xy, s, **kw):
    d.text(xy, plain(s), **kw)

def font(size, bold=False):
    try:
        return ImageFont.truetype(_DEJAVU.format("-Bold" if bold else ""), size)
    except OSError:
        try:
            return ImageFont.load_default(size=size)
        except TypeError:
            return FONT

def slanted(img, xy, text, fnt, fill, shear=0.2):
    """Draw text with a forward slant (the site's heavy-italic look); return the x after it."""
    text = plain(text)
    l, t, r, b = fnt.getbbox(text)
    w, h = r + int(shear * b) + 4, b + 4
    layer = Image.new("L", (w, h), 0)
    ImageDraw.Draw(layer).text((int(shear * b), 0), text, font=fnt, fill=255)
    layer = layer.transform((w, h), Image.AFFINE, (1, shear, 0, 0, 1, 0), resample=Image.BICUBIC)
    img.paste(Image.new("RGB", (w, h), fill), (xy[0], xy[1]), layer)
    return xy[0] + int(fnt.getlength(text))

def text_png_bytes(lines, w=920, h=150, bg=(255,255,255), fg=(0,0,0)):
    img = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(img)
    y = 16
    for ln in lines:
        d.text((16, y), ln, fill=fg, font=FONT)
        y += 22
    buf = io.BytesIO(); img.save(buf, "PNG"); return buf.getvalue()

# ---------------------------------------------------------------------------
# 02 · STEGO (easy) — PNG poster with an appended ZIP (polyglot)
# ---------------------------------------------------------------------------
def gen_stego():
    f = flag("FLAG_02_STEGO", "TRIATHLON{stego_placeholder}")
    # The poster artwork is supplied in assets/poster.png (see assets/README.md).
    # Without it, a simple poster is drawn instead. Either way the PNG is
    # re-encoded here (no metadata) and the ZIP is appended after IEND.
    art = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "poster.png")
    img = Image.open(art).convert("RGB") if os.path.isfile(art) else draw_poster()
    png = io.BytesIO(); img.save(png, "PNG", optimize=True); png = png.getvalue()

    zbuf = io.BytesIO()
    with zipfile.ZipFile(zbuf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("flag.txt", f + "\n\nNice. The poster was hiding a zip at the end.\n")
    with open(os.path.join(OUT, "decaflop_poster.png"), "wb") as fh:
        fh.write(png + zbuf.getvalue())          # PNG renders; unzip finds the trailer
    print("[02] decaflop_poster.png")


def draw_poster():
    """Fallback poster, drawn with Pillow, used when assets/poster.png is missing."""
    W, H = 800, 1000
    BLUE, DARK, MINT, INK, WHITE = (54, 67, 186), (38, 47, 138), (122, 255, 166), (16, 16, 16), (255, 255, 255)
    img = Image.new("RGB", (W, H), BLUE)
    d = ImageDraw.Draw(img)

    # top band: wordmark + event
    d.rectangle([0, 0, W, 112], fill=INK)
    x = slanted(img, (48, 30), "DÉCA", font(56, bold=True), (124, 134, 255))
    slanted(img, (x, 30), "FLOP", font(56, bold=True), WHITE)
    text(d, (W - 48, 42), "×  CHAMPIONNAT RÉGIONAL", font=font(18, bold=True), fill=WHITE, anchor="ra")
    text(d, (W - 48, 66), "DE TRIATHLON 2026", font=font(18, bold=True), fill=MINT, anchor="ra")

    # headline
    tag, tf = plain("2 NOVEMBRE, LA PLAGE"), font(20, bold=True)
    d.rectangle([48, 168, 48 + int(tf.getlength(tag)) + 24, 206], fill=MINT)
    text(d, (60, 175), tag, font=tf, fill=INK)
    size = 118                                   # largest size where the widest line fits
    while font(size, bold=True).getlength("C'EST DEMAIN") * 1.04 > W - 96 and size > 40:
        size -= 2
    hf, lead = font(size, bold=True), int(size * 1.12)
    block = 2 * lead + 26 + 30                   # two headline lines + gap + subtitle
    top = 206 + (586 - 206 - block) // 2         # centred between the date tag and the cards
    slanted(img, (44, top), "LA FINALE,", hf, WHITE)
    x = slanted(img, (44, top + lead), "C'EST ", hf, WHITE)
    slanted(img, (x, top + lead), "DEMAIN", hf, MINT)
    text(d, (50, top + 2 * lead + 26), "Nage. Vélo. Course. Venez encourager les finalistes !",
           font=font(25), fill=WHITE)

    # three legs: swim / bike / run, each in a card
    cards = [(48, "1,5 km", "NAGE"), (290, "40 km", "VÉLO"), (532, "10 km", "COURSE")]
    for cx, dist, label in cards:
        d.rectangle([cx, 586, cx + 220, 836], fill=DARK)
        d.rectangle([cx, 586, cx + 220, 594], fill=MINT)
        text(d, (cx + 110, 768), dist, font=font(34, bold=True), fill=MINT, anchor="ma")
        text(d, (cx + 110, 806), label, font=font(20, bold=True), fill=WHITE, anchor="ma")
    import math                                              # swim: three smooth waves
    for i in range(3):
        y0 = 654 + i * 28
        pts = [(x, y0 + 8 * math.sin((x - 78) / 72 * 2 * math.pi)) for x in range(78, 239, 4)]
        d.line(pts, fill=MINT, width=6, joint="curve")
    bx = 290 + 110                                           # bike
    rear, front, bb, seat, head = (bx - 58, 712), (bx + 58, 712), (bx - 6, 712), (bx - 18, 664), (bx + 38, 666)
    for wx, wy in (rear, front):
        d.ellipse([wx - 32, wy - 32, wx + 32, wy + 32], outline=MINT, width=6)
    for p1, p2 in ((rear, seat), (seat, bb), (bb, rear), (seat, head), (head, bb), (head, front)):
        d.line([p1, p2], fill=MINT, width=6)
    d.line([(bx - 30, 657), (bx - 6, 657)], fill=MINT, width=7)
    d.line([(head[0], head[1]), (head[0] + 4, 648), (head[0] + 20, 648)], fill=MINT, width=6)
    rx = 532 + 110                                           # run: runner mid-stride
    d.ellipse([rx - 6, 630, rx + 20, 656], outline=MINT, width=6)
    d.line([(rx + 4, 660), (rx - 8, 704)], fill=MINT, width=7)
    d.line([(rx - 8, 704), (rx - 34, 740)], fill=MINT, width=7)
    d.line([(rx - 8, 704), (rx + 22, 734)], fill=MINT, width=7)
    d.line([(rx + 22, 734), (rx + 36, 728)], fill=MINT, width=7)
    d.line([(rx + 1, 674), (rx - 26, 690)], fill=MINT, width=7)
    d.line([(rx + 1, 674), (rx + 30, 686)], fill=MINT, width=7)

    # footer band
    d.rectangle([0, 884, W, H], fill=MINT)
    text(d, (48, 908), "Affiche officielle. Partagez-la partout !", font=font(26, bold=True), fill=INK)
    text(d, (48, 950), "#DecaFlopTri", font=font(20), fill=INK)
    return img

# ---------------------------------------------------------------------------
# 03 · EXIF (easy) — flag + GPS + timestamp in metadata
# ---------------------------------------------------------------------------
def transition_scene(W=1280, H=853):
    """Evening photo of the floodlit transition zone: racked bikes, branded barriers."""
    import random
    rnd = random.Random(20261101)                      # deterministic picture
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    hz = int(H * 0.40)                                 # horizon
    vp = (W // 2, hz)                                  # vanishing point
    for y in range(hz):                                # night sky
        t = y / hz
        d.line([(0, y), (W, y)], fill=(int(8 + 18 * t), int(11 + 22 * t), int(30 + 40 * t)))
    ridge, x = [(0, hz)], 0                            # treeline silhouette
    while x < W:
        x += rnd.randint(14, 40)
        ridge.append((x, hz - rnd.randint(16, 64)))
    d.polygon(ridge + [(W, hz)], fill=(6, 8, 16))
    for y in range(hz, H):                             # asphalt, lighter towards the camera
        t = (y - hz) / (H - hz)
        g = int(26 + 30 * t)
        d.line([(0, y), (W, y)], fill=(g, g + 1, g + 6))
    for k in range(-6, 7):                             # faint lane markings to the vanishing point
        bx = W // 2 + k * 260
        for i in range(4, 20, 2):                      # skip the far end (no fan at the horizon)
            t0, t1 = i / 20, (i + 1) / 20
            p0 = (vp[0] + (bx - vp[0]) * t0, hz + (H - hz) * t0)
            p1 = (vp[0] + (bx - vp[0]) * t1, hz + (H - hz) * t1)
            d.line([p0, p1], fill=(70, 72, 80), width=max(1, int(4 * t1)))

    # floodlights: small halos at the lamps + soft pools of light on the ground
    halo, pool = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    lamps = [(190, hz - 175), (640, hz - 200), (1090, hz - 175)]
    for fx, fy in lamps:
        ImageDraw.Draw(halo).ellipse([fx - 70, fy - 50, fx + 70, fy + 60], fill=210)
        ImageDraw.Draw(pool).ellipse([fx - 320, H - 330, fx + 320, H + 80], fill=46)
    halo = halo.filter(ImageFilter.GaussianBlur(38))
    pool = pool.filter(ImageFilter.GaussianBlur(90))
    glow = ImageChops.add(halo, pool)
    light = Image.merge("RGB", [glow, glow.point(lambda v: int(v * 0.88)), glow.point(lambda v: int(v * 0.66))])
    img = ImageChops.add(img, light)
    d = ImageDraw.Draw(img)
    for fx, fy in lamps:
        d.line([(fx, fy), (fx, hz + 24)], fill=(14, 16, 24), width=7)
        d.rectangle([fx - 30, fy - 12, fx + 30, fy + 4], fill=(255, 250, 232))

    def bike(cx, bar_y, s, facing, frame, wheel, shadow):
        r = 30 * s
        hub_y = bar_y + 58 * s
        X = lambda dx: cx + facing * dx * s
        d.ellipse([cx - 80 * s, hub_y + r - 6 * s, cx + 80 * s, hub_y + r + 8 * s], fill=shadow)
        rear, front = (X(-46), hub_y), (X(46), hub_y)
        for hx, hy in (rear, front):
            d.ellipse([hx - r, hy - r, hx + r, hy + r], outline=wheel, width=max(2, int(4 * s)))
        bb, seat, head = (X(-6), hub_y), (X(-16), bar_y + 6 * s), (X(34), bar_y + 10 * s)
        w = max(2, int(5 * s))
        for p1, p2 in ((rear, seat), (seat, bb), (bb, rear), (seat, head), (head, bb), (head, front)):
            d.line([p1, p2], fill=frame, width=w)
        d.line([(X(-28), bar_y + 2 * s), (X(-4), bar_y + 2 * s)], fill=(16, 16, 20), width=w + 1)
        d.line([head, (X(38), head[1] - 8 * s), (X(56), head[1] - 8 * s)], fill=frame, width=w)

    # mostly dark and grey frames, a few coloured ones
    frames = ([(24, 24, 28)] * 8 + [(70, 74, 84)] * 4 + [(205, 205, 212)] * 3 +
              [(54, 67, 186)] * 2 + [(122, 255, 166)] + [(176, 38, 48)] * 2)

    def rack_row(base_y, s, shade):
        bar_y = base_y - 92 * s
        lum = max(0, min(255, int(26 + 30 * (base_y - hz) / (H - hz))))
        shadow = (int(lum * 0.55),) * 2 + (int(lum * 0.6),)
        for lx in range(int(30 * s), W, int(300 * s)):
            d.line([(lx, bar_y), (lx, base_y)], fill=tuple(int(c * shade) for c in (130, 132, 140)), width=max(2, int(5 * s)))
        x, facing = 70 * s, 1
        while x < W + 80 * s:
            if rnd.random() > 0.15:                      # some empty slots
                f = tuple(int(c * shade) for c in rnd.choice(frames))
                bike(x, bar_y, s, facing, f, tuple(int(c * shade) for c in (12, 12, 16)), shadow)
            facing = -facing                             # racked nose / tail alternately
            x += (172 + rnd.randint(-14, 14)) * s
        d.line([(0, bar_y), (W, bar_y)], fill=tuple(int(c * shade) for c in (165, 168, 176)), width=max(2, int(5 * s)))

    def barrier(y, h):                                 # DécaFlop-coloured fencing, no text
        d.rectangle([0, y, W, y + h], fill=(44, 54, 150))
        d.rectangle([0, y + h - max(3, int(h * 0.22)), W, y + h], fill=(98, 205, 133))
        for px in range(0, W, 200):
            d.line([(px, y), (px, y + h)], fill=(30, 38, 110), width=3)

    rack_row(hz + 66, 0.42, 0.5)
    barrier(hz + 72, 18)
    rack_row(hz + 196, 0.68, 0.72)
    barrier(hz + 204, 26)
    rack_row(H - 52, 1.12, 0.95)

    img = img.filter(ImageFilter.GaussianBlur(0.8))
    grain = Image.effect_noise((W, H), 26).convert("RGB")
    img = Image.blend(img, grain, 0.06)
    vig = Image.new("L", (W, H), 0)                    # vignette
    ImageDraw.Draw(vig).ellipse([-W * 0.12, -H * 0.18, W * 1.12, H * 1.18], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(130))
    return Image.composite(img, Image.new("RGB", (W, H), (0, 0, 0)), vig)

def gen_exif():
    f = flag("FLAG_03_EXIF", "TRIATHLON{exif_placeholder}")
    # The organizer-supplied photo (metadata already stripped); the drawn scene
    # is only a fallback if the asset is missing.
    photo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "transition_photo.jpg")
    img = Image.open(photo).convert("RGB") if os.path.exists(photo) else transition_scene()

    # Kalmar triathlon transition area, Sweden: 56.6634 N, 16.3568 E
    def deg(dd):
        dd = abs(dd); dmin, sec = int(dd), (dd-int(dd))*60
        mm, ss = int(sec), (sec-int(sec))*60
        return ((dmin,1),(mm,1),(int(ss*100),100))
    gps = {
        piexif.GPSIFD.GPSLatitudeRef: b"N",
        piexif.GPSIFD.GPSLatitude: deg(56.6634),
        piexif.GPSIFD.GPSLongitudeRef: b"E",
        piexif.GPSIFD.GPSLongitude: deg(16.3568),
    }
    zeroth = {
        piexif.ImageIFD.Make: b"DecaFlopCam",
        piexif.ImageIFD.Model: b"DFL-T2Cam 200",
        piexif.ImageIFD.ImageDescription: f.encode(),       # <-- the flag
        piexif.ImageIFD.Artist: b"crew:v.lindqvist",        # story clue
        piexif.ImageIFD.Software: b"DFL-T2Cam firmware 1.4",
        piexif.ImageIFD.DateTime: b"2026:11:01 18:42:11",
    }
    exif_ifd = {
        piexif.ExifIFD.DateTimeOriginal: b"2026:11:01 18:42:11",  # sabotage window
        piexif.ExifIFD.UserComment: b"ASCII\x00\x00\x00crew camera upload, transition area",
        piexif.ExifIFD.ExposureTime: (1, 800),                    # daylight, telephoto
        piexif.ExifIFD.FNumber: (56, 10),
        piexif.ExifIFD.ISOSpeedRatings: 200,
        piexif.ExifIFD.FocalLength: (70, 1),
        piexif.ExifIFD.Flash: 16,                                 # flash did not fire
    }
    exif_bytes = piexif.dump({"0th": zeroth, "Exif": exif_ifd, "GPS": gps})
    img.save(os.path.join(OUT, "transition_shot.jpg"), exif=exif_bytes, quality=85)
    print("[03] transition_shot.jpg")

# ---------------------------------------------------------------------------
# 05 · PCAP (medium) — HTTP Basic-Auth over plain HTTP; creds hold the flag
# ---------------------------------------------------------------------------
def _csum(data):
    if len(data) % 2: data += b"\x00"
    s = sum(struct.unpack("!%dH" % (len(data)//2), data))
    s = (s >> 16) + (s & 0xffff); s += (s >> 16)
    return (~s) & 0xffff

def _ipv4(src, dst, proto, payload):
    ver_ihl = 0x45; tot = 20 + len(payload)
    hdr = struct.pack("!BBHHHBBH4s4s", ver_ihl, 0, tot, 0x1c46, 0x4000, 64,
                      proto, 0, socket.inet_aton(src), socket.inet_aton(dst))
    chk = _csum(hdr)
    hdr = hdr[:10] + struct.pack("!H", chk) + hdr[12:]
    return hdr + payload

def _tcp(sport, dport, seq, ack, flags, src, dst, payload):
    off = (5 << 4)
    hdr = struct.pack("!HHIIBBHHH", sport, dport, seq, ack, off, flags, 64240, 0, 0)
    pseudo = socket.inet_aton(src) + socket.inet_aton(dst) + struct.pack("!BBH", 0, 6, len(hdr)+len(payload))
    chk = _csum(pseudo + hdr + payload)
    hdr = hdr[:16] + struct.pack("!H", chk) + hdr[18:]
    return hdr + payload

def _eth(payload):
    return struct.pack("!6s6sH", b"\x02\x00\x00\x00\x00\x02",
                       b"\x02\x00\x00\x00\x00\x01", 0x0800) + payload

def _frame(src, dst, sport, dport, seq, ack, flags, http):
    return _eth(_ipv4(src, dst, 6, _tcp(sport, dport, seq, ack, flags, src, dst, http)))

def _udp_frame(src, dst, sport, dport, payload):
    udp = struct.pack("!HHHH", sport, dport, 8 + len(payload), 0) + payload   # checksum 0 = unused
    return _eth(_ipv4(src, dst, 17, udp))

def _dns(qid, name, answer=None):
    """A minimal DNS query (or, with `answer`, its A-record response)."""
    q = b"".join(bytes([len(l)]) + l.encode() for l in name.split(".")) + b"\x00" + struct.pack("!HH", 1, 1)
    if answer is None:
        return struct.pack("!HHHHHH", qid, 0x0100, 1, 0, 0, 0) + q
    rr = struct.pack("!HHHIH", 0xC00C, 1, 1, 300, 4) + socket.inet_aton(answer)
    return struct.pack("!HHHHHH", qid, 0x8180, 1, 1, 0, 0) + q + rr

def _http_conv(c, s, cport, sport, isn_c, isn_s, req, resp):
    """One short TCP conversation: handshake, request, response, close."""
    a, b = isn_c, isn_s
    pkts = [_frame(c, s, cport, sport, a, 0, 0x02, b""),                  # SYN
            _frame(s, c, sport, cport, b, a + 1, 0x12, b""),              # SYN, ACK
            _frame(c, s, cport, sport, a + 1, b + 1, 0x10, b""),          # ACK
            _frame(c, s, cport, sport, a + 1, b + 1, 0x18, req),          # PSH, ACK: request
            _frame(s, c, sport, cport, b + 1, a + 1 + len(req), 0x18, resp),
            _frame(c, s, cport, sport, a + 1 + len(req), b + 1 + len(resp), 0x11, b"")]  # FIN, ACK
    return pkts

def gen_pcap():
    """Crew Wi-Fi around the timing booth on the eve of the final. Among the
    traffic (DNS, chip readers' syslog, the live results screen), the booth
    talks HTTP Basic to timing.decaflop.local: a first try without credentials
    (401), one with its OLD password (401), then the accepted one (200) — that
    password is the flag — and a second split with the same credentials."""
    f = flag("FLAG_05_PCAP", "TRIATHLON{pcap_placeholder}")
    good = base64.b64encode(("timingop:" + f).encode()).decode()
    old = base64.b64encode(b"timingop:chrono2025").decode()
    booth, timing, gw, tablet, screen, reader = ("10.13.37.42", "10.13.37.10", "10.13.37.1",
                                                 "10.13.37.55", "10.13.37.20", "10.13.37.61")
    ua = "User-Agent: DFlop-TimingBooth/1.2\r\n"
    def submit(bib, auth):
        h = f"Authorization: Basic {auth}\r\n" if auth else ""
        return (f"GET /timing/submit?bib={bib} HTTP/1.1\r\nHost: timing.decaflop.local\r\n{h}{ua}"
                "Connection: close\r\n\r\n").encode()
    def denied(msg):
        return ("HTTP/1.1 401 Unauthorized\r\nWWW-Authenticate: Basic realm=\"DFlop Timing\"\r\n"
                "Content-Type: text/plain\r\nConnection: close\r\n\r\n" + msg + "\r\n").encode()
    ok = ("HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\n"
          "OK split recorded. (Crew: STOP using HTTP Basic over the open booth Wi-Fi!)\r\n").encode()
    def syslog(msg):
        return _udp_frame(reader, timing, 51514, 514, f"<134>chipreader-T2: {msg}".encode())
    board_req = (b"GET /live/classement.json HTTP/1.1\r\nHost: live.decaflop.local:8080\r\n"
                 b"User-Agent: DFlop-Ecran/3.0\r\nConnection: close\r\n\r\n")
    board = (b'{"course":"finale","vague":3,"tete":[{"dossard":1077,"t":"00:58:12"},'
             b'{"dossard":1013,"t":"00:58:40"},{"dossard":1042,"t":"01:01:05"}]}')
    board_resp = (b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n\r\n" + board)
    fav_req = (b"GET /favicon.ico HTTP/1.1\r\nHost: live.decaflop.local:8080\r\nConnection: close\r\n\r\n")
    fav_resp = (b"HTTP/1.1 404 Not Found\r\nContent-Type: text/plain\r\nConnection: close\r\n\r\nNot Found\r\n")

    T = 1793558400                       # 2026-11-01 18:40:00 UTC, the eve of the final
    timeline = [                         # (seconds from T, [frames]) — the accepted login sits at T
        (-95, [syslog("tag 0x4A21 vu, porte T2")]),
        (-81, [_udp_frame(booth, gw, 53001, 53, _dns(0x1a2b, "timing.decaflop.local")),
               _udp_frame(gw, booth, 53, 53001, _dns(0x1a2b, "timing.decaflop.local", timing))]),
        (-80, _http_conv(booth, timing, 49201, 80, 7000, 91000, submit(1042, None),
                         denied("Authentication required."))),
        (-61, [_udp_frame(tablet, gw, 53113, 53, _dns(0x77c1, "live.decaflop.local")),
               _udp_frame(gw, tablet, 53, 53113, _dns(0x77c1, "live.decaflop.local", screen))]),
        (-60, _http_conv(tablet, screen, 50412, 8080, 31000, 12000, board_req, board_resp)),
        (-41, [syslog("tag 0x4A3F vu, porte T2")]),
        (-30, _http_conv(booth, timing, 49215, 80, 8000, 92000, submit(1042, old),
                         denied("Mot de passe expire, contactez l'astreinte IT."))),
        (0,   _http_conv(booth, timing, 49231, 80, 1000, 5000, submit(1042, good), ok)),
        (21,  _http_conv(booth, timing, 49240, 80, 9000, 93000, submit(1077, good), ok)),
        (34,  _http_conv(tablet, screen, 50420, 8080, 32000, 13000, fav_req, fav_resp)),
        (52,  [syslog("tag 0x4A21 vu, porte T3")]),
    ]
    with open(os.path.join(OUT, "timing_booth.pcap"), "wb") as fh:
        fh.write(struct.pack("!IHHiIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))  # global hdr (big-endian magic)
        for offset, frames in timeline:
            for i, pkt in enumerate(frames):       # a few ms between the packets of one exchange
                usec = 0 if offset == 0 and i == 3 else 1000 * (3 * i + 1)
                if offset == 0 and i < 3:          # the handshake just before 18:40:00 sharp
                    sec, usec = T - 1, 999000 - 1000 * (3 - i)
                else:
                    sec = T + offset
                fh.write(struct.pack("!IIII", sec, usec, len(pkt), len(pkt)) + pkt)
    print("[05] timing_booth.pcap")

# ---------------------------------------------------------------------------
# 07 · USB carving (medium) — a real FAT16 stick where the flag PNG was deleted
# ---------------------------------------------------------------------------
# Built by hand in pure Python (no mkfs/mtools needed, so the tests run it too).
# Deleting on FAT only marks the directory entry (first byte 0xE5) and frees the
# FAT chain: the bytes stay put. Two routes therefore work:
#   * carving: binwalk -e / foremost / CyberChef "Extract Files" find the PNG;
#   * filesystem: fls -rd lists the deleted entry, icat <inode> recovers it.
FAT_SECTOR, FAT_SECTORS = 512, 8192            # 4 MiB; 1 sector per cluster
FAT_RESERVED, FAT_COPIES, FAT_SIZE, FAT_ROOT_ENTRIES = 1, 2, 32, 512
FAT_ROOT_SECTORS = FAT_ROOT_ENTRIES * 32 // FAT_SECTOR
FAT_DATA_START = FAT_RESERVED + FAT_COPIES * FAT_SIZE + FAT_ROOT_SECTORS  # >= 4085 clusters: FAT16


def _fat_name(name):
    base, _, ext = name.upper().partition(".")
    return base.ljust(8)[:8].encode("ascii") + ext.ljust(3)[:3].encode("ascii")


def _fat_stamp(y, mo, d, h, mi):
    return ((h << 11) | (mi << 5)), (((y - 1980) << 9) | (mo << 5) | d)


def _fat_dirent(name83, attr, cluster, size, when):
    t, d = _fat_stamp(*when)
    return struct.pack("<11sBBBHHHHHHHI", name83, attr, 0, 0, t, d, d, 0, t, d, cluster, size)


def fat16_image(files, label="DECAFLOP"):
    """files: [(NAME.EXT, bytes, deleted, (y, mo, d, h, mi))] -> raw FAT16 image."""
    img = bytearray(FAT_SECTORS * FAT_SECTOR)
    boot = struct.pack("<3s8sHBHBHHBHHHII", b"\xebX\x90", b"MSDOS5.0", FAT_SECTOR, 1, FAT_RESERVED,
                       FAT_COPIES, FAT_ROOT_ENTRIES, FAT_SECTORS, 0xF8, FAT_SIZE, 32, 2, 0, 0)
    boot += struct.pack("<BBBI11s8s", 0x80, 0, 0x29, 0x20261108,
                        label.ljust(11).encode("ascii"), b"FAT16   ")
    img[:len(boot)] = boot
    img[510:512] = b"\x55\xaa"
    fat = [0xFFF8, 0xFFFF] + [0] * (FAT_SIZE * FAT_SECTOR // 2 - 2)
    root = bytearray(_fat_dirent(label.ljust(11).encode("ascii"), 0x08, 0, 0, (2026, 11, 8, 7, 30)))
    cluster = 2
    for name, data, deleted, when in files:
        n = max(1, -(-len(data) // FAT_SECTOR))
        off = (FAT_DATA_START + cluster - 2) * FAT_SECTOR
        img[off:off + len(data)] = data
        if not deleted:                     # a deleted file's chain is freed (stays 0)
            for c in range(cluster, cluster + n):
                fat[c] = c + 1 if c < cluster + n - 1 else 0xFFFF
        ent = bytearray(_fat_dirent(_fat_name(name), 0x20, cluster, len(data), when))
        if deleted:
            ent[0] = 0xE5
        root += ent
        cluster += n
    fat_bytes = struct.pack(f"<{len(fat)}H", *fat)
    for i in range(FAT_COPIES):
        o = (FAT_RESERVED + i * FAT_SIZE) * FAT_SECTOR
        img[o:o + len(fat_bytes)] = fat_bytes
    o = (FAT_RESERVED + FAT_COPIES * FAT_SIZE) * FAT_SECTOR
    img[o:o + len(root)] = root
    return bytes(img)


def gen_usb():
    f = flag("FLAG_07_USB", "TRIATHLON{usb_placeholder}")
    hidden_png = text_png_bytes(
        ["RECOVERED FILE  (was deleted from the referee USB)", "", f,
         "", "note: deleted is not erased - nice work."],
        w=940, h=150, bg=(245,245,245))
    files = [
        ("LISEZMOI.TXT", "Clé arbitrage DécaFlop Transition 2026.\r\n"
                         "Ne rien stocker de sensible ici.\r\n".encode("cp1252"), False,
         (2026, 11, 2, 9, 12)),
        ("PARCOURS.TXT", "Parcours final : natation 1,5 km, vélo 40 km, course 10 km.\r\n"
                         "Briefing arbitres : 06h45, zone de transition.\r\n".encode("cp1252"), False,
         (2026, 11, 6, 18, 40)),
        ("NOTE.TXT", b"ref rotation sheet, do not share\r\n", True, (2026, 11, 7, 22, 51)),
        ("ROTATION.PNG", hidden_png, True, (2026, 11, 7, 22, 54)),   # <-- recover this
    ]
    with open(os.path.join(OUT, "referee_usb.img"), "wb") as fh:
        fh.write(fat16_image(files))
    print("[07] referee_usb.img")

# ---------------------------------------------------------------------------
# 08 · Le Signal Fantôme (medium) — a rogue device on the booth segment
#
# Cleartext only (no WPA handshake to crack): `strings`, tshark or CyberChef
# are enough. The rogue's MAC + IP are a CLUE for the finale, not the flag; the
# flag is in the HTTP response the SAP gateway sends back to the rogue.
# Built with raw struct like 05 (no scapy dependency in the toolbox image).
# ---------------------------------------------------------------------------
def _mac(text):
    return bytes(int(x, 16) for x in text.split(":"))

def _eth2(dst_mac, src_mac, ethertype, payload):
    return struct.pack("!6s6sH", _mac(dst_mac), _mac(src_mac), ethertype) + payload

def _arp(op, sha, spa, tha, tpa):
    body = struct.pack("!HHBBH6s4s6s4s", 1, 0x0800, 6, 4, op, _mac(sha),
                       socket.inet_aton(spa), _mac(tha), socket.inet_aton(tpa))
    dst = "ff:ff:ff:ff:ff:ff" if op == 1 else tha
    return _eth2(dst, sha, 0x0806, body)

def _udp_frame_mac(smac, dmac, src, dst, sport, dport, payload):
    hdr = struct.pack("!HHHH", sport, dport, 8 + len(payload), 0)
    pseudo = socket.inet_aton(src) + socket.inet_aton(dst) + struct.pack("!BBH", 0, 17, len(hdr) + len(payload))
    chk = _csum(pseudo + hdr + payload) or 0xffff
    hdr = hdr[:6] + struct.pack("!H", chk)
    return _eth2(dmac, smac, 0x0800, _ipv4(src, dst, 17, hdr + payload))

def _tcp_frame(smac, dmac, src, dst, sport, dport, seq, ack, flags, data=b""):
    return _eth2(dmac, smac, 0x0800, _ipv4(src, dst, 6, _tcp(sport, dport, seq, ack, flags, src, dst, data)))

def _dns_name(name):
    return b"".join(bytes([len(x)]) + x.encode() for x in name.split(".")) + b"\x00"

def _dns_query(txid, name):
    return struct.pack("!HHHHHH", txid, 0x0100, 1, 0, 0, 0) + _dns_name(name) + struct.pack("!HH", 1, 1)

def _dns_answer(txid, name, ip):
    return (struct.pack("!HHHHHH", txid, 0x8180, 1, 1, 0, 0) + _dns_name(name) + struct.pack("!HH", 1, 1)
            + struct.pack("!HHHIH", 0xc00c, 1, 1, 300, 4) + socket.inet_aton(ip))

PHANTOM_ZIP_PASSWORD = "infected"      # the usual malware-sample convention

# The rogue device of challenge 08. The War Room finale (warroom/app.py) accepts
# these as the "equipement fantome" answer and reads the SAME env var names with
# the SAME defaults; tests/test_warroom.py fails if the two ever diverge. If you
# override them, set them in .env so the handouts and the War Room both see them.
ROGUE_MAC = flag("ROGUE_MAC", "") or "aa:bb:cc:dd:ee:42"      # empty counts as unset
ROGUE_IP = flag("ROGUE_IP", "") or "10.10.0.42"

def gen_phantom():
    import random, datetime
    f = os.environ.get("FLAG_08_PHANTOM") or flag("FLAG_08", "TRIATHLON{phantom_placeholder}")
    rnd = random.Random(0x08)                                  # stable jitter and ISNs
    t0 = datetime.datetime(2026, 11, 1, 18, 40, 0, tzinfo=datetime.timezone.utc).timestamp()

    # Legitimate booth segment 10.10.0.0/24 (+ the router, which also answers DNS)
    GW   = ("10.10.0.1", "00:0c:29:4e:71:01")
    BOOTH, CHIP, SCREEN = (("10.10.0.5", "3c:52:82:7e:90:05"), ("10.10.0.6", "b8:27:eb:3c:11:06"),
                           ("10.10.0.7", "dc:a6:32:19:ab:07"))
    ROGUE = (ROGUE_IP, ROGUE_MAC)                              # does not belong here
    SAP_IP = "10.20.0.30"                                      # behind the router

    pkts = []                                                  # (seconds after t0, frame)
    def add(t, frame):
        pkts.append((t, frame))

    # --- smoke: ARP chatter (12 frames) ---
    for i, (a, b) in enumerate([(BOOTH, CHIP), (SCREEN, BOOTH), (BOOTH, SCREEN), (CHIP, GW),
                                (SCREEN, GW), (BOOTH, CHIP)]):
        t = 3 + i * 19 + rnd.random()
        add(t, _arp(1, a[1], a[0], "00:00:00:00:00:00", b[0]))
        add(t + 0.0004, _arp(2, b[1], b[0], a[1], a[0]))

    # --- smoke: chip-reader syslog to the booth collector (12 frames) ---
    for i in range(12):
        t = 5 + i * 9.7 + rnd.random()
        stamp = datetime.datetime.fromtimestamp(t0 + t, datetime.timezone.utc)
        msg = (f"<14>Nov  1 {stamp:%H:%M:%S} chip-reader-01 chipd[311]: tag read ok "
               f"epc=E2801160{rnd.randrange(16**8):08X} bib={1040 + rnd.randrange(30)} "
               f"ant={1 + i % 2} rssi=-{45 + rnd.randrange(15)}").encode()
        add(t, _udp_frame_mac(CHIP[1], BOOTH[1], CHIP[0], BOOTH[0], 40514, 514, msg))

    # --- smoke: DNS from the results screen and booth PC (16 frames) ---
    names = [("timing.decaflop.local", "10.10.0.5"), ("results.decaflop.local", "10.20.0.12"),
             ("ntp.decaflop.local", "10.10.0.1"), ("syslog.decaflop.local", "10.10.0.5")]
    for i in range(8):
        name, ip = names[i % 4]
        host = SCREEN if i % 2 == 0 else BOOTH
        t = 8 + i * 14.3 + rnd.random()
        txid = rnd.randrange(65536); sp = 33000 + rnd.randrange(2000)
        add(t, _udp_frame_mac(host[1], GW[1], host[0], GW[0], sp, 53, _dns_query(txid, name)))
        add(t + 0.002, _udp_frame_mac(GW[1], host[1], GW[0], host[0], 53, sp, _dns_answer(txid, name, ip)))

    # --- the phantom: first sign of the rogue (gratuitous ARP, then asks for the router) ---
    add(7.31, _arp(1, ROGUE[1], ROGUE[0], "00:00:00:00:00:00", ROGUE[0]))
    add(9.02, _arp(1, ROGUE[1], ROGUE[0], "00:00:00:00:00:00", GW[0]))
    add(9.0224, _arp(2, GW[1], GW[0], ROGUE[1], ROGUE[0]))

    # --- the rogue resolves the SAP gateway, then registers a program over HTTP ---
    qname = "dfl-sap.decaflop.local"
    add(62.40, _udp_frame_mac(ROGUE[1], GW[1], ROGUE[0], GW[0], 51877, 53, _dns_query(0x4242, qname)))
    add(62.4026, _udp_frame_mac(GW[1], ROGUE[1], GW[0], ROGUE[0], 53, 51877, _dns_answer(0x4242, qname, SAP_IP)))

    body_req = f"program=Z_EXPLOIT_RFC&host={ROGUE_IP}".encode()
    req = (b"POST /sap/gw/register HTTP/1.1\r\n"
           b"Host: dfl-sap.decaflop.local:8014\r\n"
           b"User-Agent: SAP-RFC-Exploit\r\n"
           b"Content-Type: application/x-www-form-urlencoded\r\n"
           + f"Content-Length: {len(body_req)}\r\n".encode() +
           b"Connection: close\r\n\r\n" + body_req)
    body_resp = ("Programme Z_EXPLOIT_RFC enregistré avec succès sur la passerelle.\n"
                 f"Clé d'enregistrement : {f}\n").encode("utf-8")
    resp = (b"HTTP/1.1 200 OK\r\nContent-Type: text/plain; charset=utf-8\r\n"
            + f"Content-Length: {len(body_resp)}\r\n".encode() +
            b"Connection: close\r\n\r\n" + body_resp)

    c_isn, s_isn = rnd.randrange(1 << 31), rnd.randrange(1 << 31)
    cm, sm, cip, sp_ = ROGUE[1], GW[1], ROGUE[0], 51878        # the router carries it to the gateway
    def to_sap(t, seq, ack, flags, data=b""):
        add(t, _tcp_frame(cm, sm, cip, SAP_IP, sp_, 8014, seq, ack, flags, data))
    def from_sap(t, seq, ack, flags, data=b""):
        add(t, _tcp_frame(sm, cm, SAP_IP, cip, 8014, sp_, seq, ack, flags, data))
    t = 63.10
    to_sap(t, c_isn, 0, 0x02)                                              # SYN
    from_sap(t + 0.0011, s_isn, c_isn + 1, 0x12)                           # SYN,ACK
    to_sap(t + 0.0014, c_isn + 1, s_isn + 1, 0x10)                         # ACK
    to_sap(t + 0.0030, c_isn + 1, s_isn + 1, 0x18, req)                    # POST
    from_sap(t + 0.0042, s_isn + 1, c_isn + 1 + len(req), 0x10)            # ACK
    from_sap(t + 0.2610, s_isn + 1, c_isn + 1 + len(req), 0x18, resp)      # 200 OK + flag
    to_sap(t + 0.2622, c_isn + 1 + len(req), s_isn + 1 + len(resp), 0x10)  # ACK
    from_sap(t + 0.2625, s_isn + 1 + len(resp), c_isn + 1 + len(req), 0x11)  # FIN,ACK
    to_sap(t + 0.2640, c_isn + 1 + len(req), s_isn + 2 + len(resp), 0x11)  # FIN,ACK
    from_sap(t + 0.2651, s_isn + 2 + len(resp), c_isn + 2 + len(req), 0x10)  # ACK

    pkts.sort(key=lambda x: x[0])
    pcap_path = os.path.join(OUT, "phantom_signal.pcap")
    with open(pcap_path, "wb") as fh:
        fh.write(struct.pack("!IHHiIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1))   # same header as 05
        for t, pkt in pkts:
            ts = t0 + t
            fh.write(struct.pack("!IIII", int(ts), int((ts % 1) * 1_000_000), len(pkt), len(pkt)) + pkt)
    # EDR-safe packaging: corporate EDR tends to quarantine a bare capture holding
    # an exploit user-agent, so players get it as a ZIP with the usual sample
    # password. This is only a wrapper (the password is printed next to the file
    # on the share); it is not part of the puzzle. The raw pcap stays in OUT for
    # organisers and tests but is not on the share's file map.
    out_zip = os.path.join(OUT, "phantom_signal.zip")
    if os.path.exists(out_zip):
        os.remove(out_zip)
    subprocess.run(["zip", "-j", "-P", PHANTOM_ZIP_PASSWORD, out_zip, pcap_path],
                   check=True, stdout=subprocess.DEVNULL)
    print("[08] phantom_signal.pcap, phantom_signal.zip (password:", PHANTOM_ZIP_PASSWORD + ")")

# ---------------------------------------------------------------------------
# 09 · SAP USR02 (HARD, finale) — identify + crack the saboteur's legacy hash
# ---------------------------------------------------------------------------
def gen_sap():
    f = flag("FLAG_09_SAP_USR02", "TRIATHLON{sap_placeholder}")
    saboteur = flag("SABOTEUR_NAME", "viktor_lindqvist").replace("_", " ").title()
    # NOTE: real SAP CODVN B (BCODE, hashcat -m 7700) is fiddly to reproduce
    # reliably offline, so for a self-hosted event we model the *legacy
    # MD5-based* nature of CODVN B with a plain MD5 of the upper-cased password.
    # The organizer writeup is explicit about this simplification.
    def codvn_b(pw):   # simplified legacy hash
        return hashlib.md5(pw.upper().encode()).hexdigest().upper()

    operator_pw = "CHIP7"            # the crackable password (also the zip password)
    rows = [
        # MANDT,BNAME,BCODE,CODVN,UFLAG,TRDAT,LTIME
        ("001", "RESULTS_ADMIN", codvn_b("ADMIN2019"), "B", "64", "20260715", "091500"),
        ("001", "VLINDQVIST",    codvn_b(operator_pw), "B", "00", "20261101", "184230"),
        ("001", "MSORENSEN",     codvn_b("SUMMER"),    "B", "00", "20261028", "133010"),
        ("001", "JKOWALSKI",     codvn_b("SWIM2020"),   "B", "00", "20261030", "171240"),
        ("000", "SAP*",          "",                    "A", "00", "20260101", "000000"),
    ]
    with open(os.path.join(OUT, "SAP_USR02_export.csv"), "w") as fh:
        fh.write("MANDT,BNAME,BCODE,CODVN,UFLAG,TRDAT,LTIME\n")
        for r in rows:
            fh.write(",".join(r) + "\n")

    with open(os.path.join(OUT, "sap_hint.txt"), "w") as fh:
        fh.write(
"""SAP DFlop ERP, export of table USR02 (user master / logon data).

Columns: MANDT=client, BNAME=user, BCODE=legacy password hash,
         CODVN=hash version, UFLAG=lock (64=locked), TRDAT=last logon date,
         LTIME=last logon time.

The authoritative results table ZRACE_RESULT was changed on 2026-11-01,
around 18:42. Find the user whose LAST LOGON matches that window, then prove
it by recovering their password.

CODVN 'B' (BCODE) is the old, weak, MD5-based SAP hashing scheme. For this
exercise each BCODE is MD5(UPPERCASE(password)). Crack the suspect's hash
(a tiny wordlist.txt is provided; upper-case each word before hashing, e.g.
hashcat -m 0 -j u). The recovered password
is the passphrase for case_file.zip, which contains the final flag and names
the saboteur.

(For reference: real-world SAP CODVN B is hashcat mode 7700.)
""")

    # The crew's test wordlist. It also has to crack challenge 10's HS256 secret
    # offline (HOSTING.md promises 09 and 10 need nothing else), so it carries
    # JWT_SECRET, the same value docker-compose gives challenges 10 and 11.
    jwt_secret = os.environ.get("JWT_SECRET") or "DecaFlop2026"
    words = ["spring","summer","swim2020","admin2019","triathlon","results",
             "chip7","wetsuit","transition","sweden","kalmar","password",
             "decaflop","DecaFlop2025",jwt_secret,"Transition2026","timing","aero"]
    with open(os.path.join(OUT, "wordlist.txt"), "w") as fh:
        fh.write("\n".join(dict.fromkeys(words)) + "\n")

    # password-protected zip with the finale flag + story
    with tempfile.TemporaryDirectory() as td:
        fp = os.path.join(td, "flag.txt")
        with open(fp, "w") as fh:
            fh.write(
f"""CASE CLOSED.

{f}

The last logon on table ZRACE_RESULT before the sabotage was user VLINDQVIST
(client 001), 2026-11-01 18:42, the same timestamp as the transition photo, the
same operator seen in the IDOR audit log and the results-admin accounts.

The saboteur is: {saboteur} (SAP user VLINDQVIST).
He swapped the timing-chip assignments to rig the final race.
""")
        out_zip = os.path.join(OUT, "case_file.zip")
        if os.path.exists(out_zip): os.remove(out_zip)
        subprocess.run(["zip", "-j", "-P", operator_pw, out_zip, fp],
                       check=True, stdout=subprocess.DEVNULL)
    print("[09] SAP_USR02_export.csv, sap_hint.txt, wordlist.txt, case_file.zip")

# ---------------------------------------------------------------------------
# 13 · SAP GUI shortcut (EASY) — a saved password inside a .sap shortcut
# ---------------------------------------------------------------------------
def gen_sap_shortcut():
    f = flag("FLAG_13_SAP_SHORTCUT", "TRIATHLON{shortcut_placeholder}")
    # SAP GUI shortcut (.sap) files can store a logon password. Real SAP GUI
    # obfuscates it; for this training file the Password field is simply the
    # base64 of the flag (the writeup is explicit about the simplification).
    pw = base64.b64encode(f.encode()).decode()
    content = (
        "; Raccourci SAP GUI - DFlop ERP (production)\r\n"
        "; Systeme DFL, mandant 001 : le systeme de production DecaFlop ERP.\r\n"
        "; Meme systeme que l'export de la table USR02 et que le gateway SAP DFlop.\r\n"
        "[System]\r\n"
        "Name=DFL\r\n"
        "Client=001\r\n"
        "[User]\r\n"
        "Name=MSORENSEN\r\n"
        "Language=FR\r\n"
        f"Password={pw}\r\n"
        "[Function]\r\n"
        "Command=SU01\r\n"
        "Title=DFlop ERP (production, mandant 001) - Maintenance des utilisateurs\r\n"
        "[Configuration]\r\n"
        "GuiSize=Normal window\r\n"
        "[Options]\r\n"
        "Reuse=1\r\n")
    with open(os.path.join(OUT, "dflop_erp.sap"), "w", newline="") as fh:
        fh.write(content)
    print("[13] dflop_erp.sap")


# ---------------------------------------------------------------------------
# 15 · ABAP hardcoded credential (MEDIUM) — read the source, assemble the secret
# ---------------------------------------------------------------------------
def gen_sap_abap():
    f = flag("FLAG_15_SAP_ABAP", "TRIATHLON{abap_placeholder}")
    # The export token is hard-coded, but not in one piece and not in one place:
    # - grep finds a complete-looking TRIATHLON{...}: the token of the
    #   non-production branch (sy-sysid <> 'DFL'), refused by the results
    #   system. The header says DFL is production (the gateway of 14, too);
    # - the real token is three pieces, assigned out of order and joined as
    #   lv_k3 + lv_k1 + lv_k2, with no comment giving the order;
    # - lv_k1 is stored backwards and turned round by FORM normalize
    #   (reverse( )): one CyberChef "Reverse".
    n = len(f); a, b = n // 3, 2 * n // 3
    p1, p2, p3 = f[:a], f[a:b], f[b:]
    dev = "TRIATHLON{dev_" + hashlib.sha256(f.encode()).hexdigest()[:10] + "}"   # stable per event
    abap = f"""*&---------------------------------------------------------------------*
*& Report ZDFLOP_RESULT_EXPORT
*& Exporte la table ZRACE_RESULT vers le systeme de resultats via RFC.
*& Auteur: equipe Basis DFlop   Mandant: 001
*& Paysage: DFD (developpement) -> DFQ (qualification) -> DFL (production)
*&---------------------------------------------------------------------*
REPORT zdflop_result_export.

CONSTANTS: gc_dest  TYPE rfcdest VALUE 'DFLOP_RESULT',
           gc_user  TYPE string  VALUE 'RESULTS_SVC'.

DATA: lv_token TYPE string,
      lv_k1    TYPE string,
      lv_k2    TYPE string,
      lv_k3    TYPE string.

START-OF-SELECTION.

  IF sy-sysid <> 'DFL'.
*   Hors production : jeton de test, refuse par le systeme de resultats.
    lv_token = '{dev}'.
  ELSE.
*   Jeton d'export (ne pas committer, ne pas tracer).
    lv_k2 = '{p3}'.
    lv_k1 = '{p2[::-1]}'.
    lv_k3 = '{p1}'.
    PERFORM normalize CHANGING lv_k1.
    CONCATENATE lv_k3 lv_k1 lv_k2 INTO lv_token.
  ENDIF.

  CALL FUNCTION 'Z_RESULT_PUSH'
    DESTINATION gc_dest
    EXPORTING
      iv_user  = gc_user
      iv_token = lv_token
    EXCEPTIONS
      system_failure        = 1
      communication_failure = 2.

  IF sy-subrc = 0.
    WRITE: / 'Export ZRACE_RESULT: OK'.
  ELSE.
    WRITE: / 'Export ZRACE_RESULT: echec', sy-subrc.
  ENDIF.

*&---------------------------------------------------------------------*
*& Form NORMALIZE
*&---------------------------------------------------------------------*
FORM normalize CHANGING cv_part TYPE string.
  cv_part = reverse( cv_part ).
ENDFORM.
"""
    lisezmoi = (
        "Lisez-moi : rapport ZDFLOP_RESULT_EXPORT\n"
        "\n"
        "- Le jeton n'est pas stocké en un seul morceau : aucune ligne ne le contient en entier.\n"
        "- Vérifiez sur quel système (sy-sysid) chaque branche du IF s'exécute : l'en-tête dit lequel est la production.\n"
        "- Cherchez l'instruction CONCATENATE : l'ordre des variables y compte, pas l'ordre des affectations.\n"
        "- Un PERFORM ... CHANGING peut transformer une variable avant qu'elle ne serve : lisez le FORM appelé.\n"
        "- Rappel : le wiki de l'intranet propose l'article \"Lire du code ABAP (notions minimales)\".\n"
    )
    # Hard guarantees, checked at generation time: the whole flag is in neither file.
    assert f not in abap and f not in lisezmoi and dev != f
    # UTF-8, LF line endings, whatever the host OS is
    for name, text in (("ZDFLOP_RESULT_EXPORT.abap", abap), ("abap_lisezmoi.txt", lisezmoi)):
        with open(os.path.join(OUT, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
    print("[15] ZDFLOP_RESULT_EXPORT.abap, abap_lisezmoi.txt")


if __name__ == "__main__":
    gen_stego(); gen_exif(); gen_pcap(); gen_usb(); gen_phantom(); gen_sap()
    gen_sap_shortcut(); gen_sap_abap()
    print("\nAll handouts written to", OUT)
