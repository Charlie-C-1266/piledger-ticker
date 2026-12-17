# Minimal I2C driver for SSD1306 (and SH1106) monochrome OLEDs.
import framebuf
from micropython import const

_SET_CONTRAST = const(0x81)
_SET_ENTIRE_ON = const(0xA4)
_SET_NORM_INV = const(0xA6)
_SET_DISP = const(0xAE)
_SET_MEM_ADDR = const(0x20)
_SET_COL_ADDR = const(0x21)
_SET_PAGE_ADDR = const(0x22)
_SET_DISP_START_LINE = const(0x40)
_SET_SEG_REMAP = const(0xA0)
_SET_MUX_RATIO = const(0xA8)
_SET_COM_OUT_DIR = const(0xC0)
_SET_DISP_OFFSET = const(0xD3)
_SET_COM_PIN_CFG = const(0xDA)
_SET_DISP_CLK_DIV = const(0xD5)
_SET_PRECHARGE = const(0xD9)
_SET_VCOM_DESEL = const(0xDB)
_SET_CHARGE_PUMP = const(0x8D)


class SSD1306_I2C(framebuf.FrameBuffer):
    def __init__(self, width, height, i2c, addr=0x3C, flip=False):
        self.width = width
        self.height = height
        self.pages = height // 8
        self.buffer = bytearray(self.pages * width)
        super().__init__(self.buffer, width, height, framebuf.MONO_VLSB)
        self.i2c = i2c
        self.addr = addr
        self.flip = flip
        self._cmd = bytearray(2)
        self._data = [b"\x40", None]
        self.init_display()

    def init_display(self):
        for cmd in (
            _SET_DISP,
            _SET_MEM_ADDR, 0x00,
            _SET_DISP_START_LINE,
            _SET_SEG_REMAP | (0 if self.flip else 1),
            _SET_MUX_RATIO, self.height - 1,
            _SET_COM_OUT_DIR | (0 if self.flip else 0x08),
            _SET_DISP_OFFSET, 0x00,
            _SET_COM_PIN_CFG, 0x02 if self.width > 2 * self.height else 0x12,
            _SET_DISP_CLK_DIV, 0x80,
            _SET_PRECHARGE, 0xF1,
            _SET_VCOM_DESEL, 0x30,
            _SET_CONTRAST, 0xFF,
            _SET_ENTIRE_ON,
            _SET_NORM_INV,
            _SET_CHARGE_PUMP, 0x14,
            _SET_DISP | 0x01,
        ):
            self.write_cmd(cmd)
        self.fill(0)
        self.show()

    def write_cmd(self, cmd):
        self._cmd[0] = 0x80
        self._cmd[1] = cmd
        self.i2c.writeto(self.addr, self._cmd)

    def poweroff(self):
        self.write_cmd(_SET_DISP)

    def poweron(self):
        self.write_cmd(_SET_DISP | 0x01)

    def contrast(self, value):
        self.write_cmd(_SET_CONTRAST)
        self.write_cmd(value)

    def show(self):
        for cmd in (_SET_COL_ADDR, 0, self.width - 1, _SET_PAGE_ADDR, 0, self.pages - 1):
            self.write_cmd(cmd)
        self._data[1] = self.buffer
        self.i2c.writevto(self.addr, self._data)


class SH1106_I2C(SSD1306_I2C):
    """1.3" OLEDs: 132-column RAM, no horizontal addressing mode."""

    def show(self):
        mv = memoryview(self.buffer)
        for page in range(self.pages):
            self.write_cmd(0xB0 | page)
            self.write_cmd(0x02)  # column low nibble (2-pixel offset)
            self.write_cmd(0x10)  # column high nibble
            self._data[1] = mv[page * self.width:(page + 1) * self.width]
            self.i2c.writevto(self.addr, self._data)
