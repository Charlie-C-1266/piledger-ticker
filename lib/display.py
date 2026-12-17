# Display back-ends: an I2C OLED, or the USB serial console when no OLED is
# connected (handy for a first test with a bare Pico).
import framebuf

# 8x8 glyphs the built-in framebuf font lacks. One byte per row, bit 7 = left.
GLYPHS = {
    "£": b"\x38\x44\x40\xf0\x40\x40\xfc\x00",
    "€": b"\x3c\x42\xf0\x40\xf0\x42\x3c\x00",
}


def _console_line(screen, page, total, stale):
    flag = " [STALE]" if stale else ""
    body = " | ".join([screen.big] + list(screen.lines))
    return "[%d/%d] %s: %s%s" % (page + 1, total, screen.title, body, flag)


class ConsoleDisplay:
    def __init__(self):
        self._last = None

    def show(self, screen, page, total, stale):
        line = _console_line(screen, page, total, stale)
        if line != self._last:
            print(line)
            self._last = line


class OledDisplay:
    def __init__(self, oled):
        self.o = oled
        self.w = oled.width
        self.h = oled.height
        self._buf = bytearray(8)
        self._fb = framebuf.FrameBuffer(self._buf, 8, 8, framebuf.MONO_HLSB)
        self._console = ConsoleDisplay()

    def _char(self, ch, x, y, scale, c):
        bits = GLYPHS.get(ch)
        if bits is None:
            self._fb.fill(0)
            self._fb.text(ch, 0, 0, 1)
            bits = self._buf
        for row in range(8):
            b = bits[row]
            if not b:
                continue
            for col in range(8):
                if b & (0x80 >> col):
                    if scale == 1:
                        self.o.pixel(x + col, y + row, c)
                    else:
                        self.o.fill_rect(x + col * scale, y + row * scale, scale, scale, c)

    def text(self, s, x, y, scale=1, c=1):
        for ch in s:
            self._char(ch, x, y, scale, c)
            x += 8 * scale

    def show(self, screen, page, total, stale):
        o = self.o
        o.fill(0)
        # Title bar: inverted, page counter (or "!" when data is stale) on the right.
        o.fill_rect(0, 0, self.w, 10, 1)
        tag = "!" if stale else "%d/%d" % (page + 1, total)
        room = self.w // 8 - len(tag) - 1
        self.text(screen.title[:room], 1, 1, 1, 0)
        self.text(tag, self.w - 8 * len(tag) - 1, 1, 1, 0)
        # Headline figure, 2x if it fits.
        scale = 2 if len(screen.big) * 16 <= self.w else 1
        bx = max(0, (self.w - len(screen.big) * 8 * scale) // 2)
        by = 14 if scale == 2 else 18
        self.text(screen.big, bx, by, scale, 1)
        if self.h >= 64:
            for i, line in enumerate(screen.lines[:2]):
                y = 38 + i * 13
                if i == 0 and screen.alert:
                    o.fill_rect(0, y - 2, self.w, 12, 1)
                    self.text(line, 0, y, 1, 0)
                else:
                    self.text(line, 0, y, 1, 1)
        o.show()
        self._console.show(screen, page, total, stale)


def create(cfg):
    kind = getattr(cfg, "DISPLAY", "ssd1306")
    if kind in ("ssd1306", "sh1106"):
        try:
            from machine import I2C, Pin
            import ssd1306

            i2c = I2C(
                getattr(cfg, "I2C_ID", 0),
                sda=Pin(getattr(cfg, "I2C_SDA", 4)),
                scl=Pin(getattr(cfg, "I2C_SCL", 5)),
                freq=400000,
            )
            addr = getattr(cfg, "OLED_ADDR", 0x3C)
            found = i2c.scan()
            if addr in found:
                cls = ssd1306.SH1106_I2C if kind == "sh1106" else ssd1306.SSD1306_I2C
                oled = cls(
                    getattr(cfg, "OLED_WIDTH", 128),
                    getattr(cfg, "OLED_HEIGHT", 64),
                    i2c,
                    addr=addr,
                    flip=getattr(cfg, "OLED_FLIP", False),
                )
                print("OLED (%s) at 0x%02x" % (kind, addr))
                return OledDisplay(oled)
            print("No OLED at 0x%02x (I2C found %s); using serial console" % (addr, [hex(a) for a in found]))
        except Exception as e:
            print("OLED init failed (%r); using serial console" % (e,))
    return ConsoleDisplay()
