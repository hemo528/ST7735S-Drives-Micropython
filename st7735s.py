"""
ST7735S 1.8寸TFT屏幕驱动
ESP32S3 + Micropython
支持硬件SPI和缓冲区优化
版本: 2.1
"""

import machine
import time
import gc

class ST7735S:
    def __init__(self, dc=2, cs=10, rst=1, scl=4, sda=3, bl=None, use_dma=True):
        self.dc = machine.Pin(dc, machine.Pin.OUT)
        self.cs = machine.Pin(cs, machine.Pin.OUT)
        self.rst = machine.Pin(rst, machine.Pin.OUT)
        self.bl = machine.Pin(bl, machine.Pin.OUT) if bl is not None else None

        self.spi = machine.SPI(1, baudrate=40000000, polarity=0, phase=0,
                               sck=machine.Pin(scl), mosi=machine.Pin(sda))

        self.use_dma = use_dma
        self.width = 128
        self.height = 160
        self.xstart = 0
        self.ystart = 0

        try:
            self.dma_buf = bytearray(self.width * self.height * 2)
            if self.use_dma:
                try:
                    self.spi.init(baudrate=40000000, polarity=0, phase=0)
                    self.use_dma = True
                except:
                    self.use_dma = False
            else:
                self.use_dma = False
        except MemoryError:
            self.use_dma = False
            gc.collect()
            self.dma_buf = bytearray(self.width * self.height // 2 * 2)

        self.reset()
        self.init()
        if self.bl:
            self.bl.value(1)

    def reset(self):
        self.rst.value(0)
        time.sleep_ms(50)
        self.rst.value(1)
        time.sleep_ms(50)

    def write_cmd(self, cmd):
        self.cs.value(0)
        self.dc.value(0)
        self.spi.write(bytearray([cmd]))
        self.cs.value(1)

    def write_data(self, data):
        self.cs.value(0)
        self.dc.value(1)
        if isinstance(data, int):
            self.spi.write(bytearray([data]))
        else:
            self.spi.write(bytearray(data))
        self.cs.value(1)

    def write_data_dma(self, data):
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(data)
        self.cs.value(1)

    def write_data_fast(self, data):
        self.dc.value(1)
        self.spi.write(data)

    def init(self):
        self.write_cmd(0x01)
        time.sleep_ms(120)

        self.write_cmd(0x11)
        time.sleep_ms(120)

        self.write_cmd(0x21)

        self.write_cmd(0xB1)
        self.write_data([0x00, 0x1F, 0x1F])

        self.write_cmd(0xB2)
        self.write_data([0x00, 0x1F, 0x1F])

        self.write_cmd(0xB3)
        self.write_data([0x00, 0x1F, 0x1F, 0x00, 0x1F, 0x1F])

        self.write_cmd(0xB4)
        self.write_data([0x07])

        self.write_cmd(0xC0)
        self.write_data([0xA2, 0x02, 0x84])

        self.write_cmd(0xC1)
        self.write_data([0xC5])

        self.write_cmd(0xC2)
        self.write_data([0x0D, 0x00])

        self.write_cmd(0xC3)
        self.write_data([0x8D, 0x2A])

        self.write_cmd(0xC4)
        self.write_data([0x8D, 0xEE])

        self.write_cmd(0xC5)
        self.write_data([0x0D])

        self.write_cmd(0xE0)
        self.write_data([0x12, 0x1C, 0x10, 0x18, 0x33, 0x2C, 0x26, 0x2F, 0x28, 0x3F, 0x00, 0x37, 0x39, 0x00, 0x1D, 0x00])

        self.write_cmd(0xE1)
        self.write_data([0x12, 0x1C, 0x10, 0x18, 0x2D, 0x26, 0x23, 0x2F, 0x28, 0x3F, 0x00, 0x37, 0x39, 0x00, 0x1D, 0x00])

        self.write_cmd(0x3A)
        self.write_data([0x05])

        self.write_cmd(0x36)
        self.write_data([0x08])

        self.write_cmd(0x29)
        time.sleep_ms(120)

    def fix_color(self, color):
        r = (color >> 11) & 0x1F
        g = (color >> 5) & 0x3F
        b = color & 0x1F

        fixed = (b << 11) | (g << 5) | r

        return (~fixed) & 0xFFFF

    def set_window(self, x0, y0, x1, y1):
        self.write_cmd(0x2A)
        self.write_data([0x00, x0 + self.xstart, 0x00, x1 + self.xstart])

        self.write_cmd(0x2B)
        self.write_data([0x00, y0 + self.ystart, 0x00, y1 + self.ystart])

        self.write_cmd(0x2C)

    def show_image(self, image, x=0, y=0, w=None, h=None):
        if w is None:
            w = self.width
        if h is None:
            h = self.height

        self.set_window(x, y, x + w - 1, y + h - 1)
        self.cs.value(0)
        self.dc.value(1)
        self.spi.write(image)
        self.cs.value(1)

    def clear(self, color=0x0000):
        self.set_window(0, 0, self.width - 1, self.height - 1)
        self.cs.value(0)
        self.dc.value(1)
        color_fixed = self.fix_color(color)
        color_bytes = (color_fixed >> 8) & 0xFF, color_fixed & 0xFF

        for i in range(0, self.width * self.height * 2, 2):
            self.dma_buf[i] = color_bytes[0]
            self.dma_buf[i + 1] = color_bytes[1]

        self.spi.write(bytes(self.dma_buf))
        self.cs.value(1)

    def fill_rect(self, x, y, w, h, color):
        if x < 0 or y < 0 or w <= 0 or h <= 0:
            return
        if x + w > self.width:
            w = self.width - x
        if y + h > self.height:
            h = self.height - y

        self.set_window(x, y, x + w - 1, y + h - 1)
        self.cs.value(0)
        self.dc.value(1)
        color_fixed = self.fix_color(color)
        color_bytes = (color_fixed >> 8) & 0xFF, color_fixed & 0xFF

        pixels = w * h
        if pixels > len(self.dma_buf) // 2:
            rect_buf = bytearray(pixels * 2)
            target_buf = rect_buf
        else:
            target_buf = self.dma_buf

        for i in range(0, pixels * 2, 2):
            target_buf[i] = color_bytes[0]
            target_buf[i + 1] = color_bytes[1]

        self.spi.write(bytes(target_buf[:pixels * 2]))
        self.cs.value(1)

    def fill(self, color):
        self.clear(color)

    def draw_point(self, x, y, color):
        if 0 <= x < self.width and 0 <= y < self.height:
            self.set_window(x, y, x, y)
            self.cs.value(0)
            self.dc.value(1)
            color_fixed = self.fix_color(color)
            self.spi.write(bytearray([color_fixed >> 8, color_fixed & 0xFF]))
            self.cs.value(1)

    def draw_rect(self, x, y, w, h, color):
        if w <= 0 or h <= 0:
            return
        w = min(w, self.width - x) if x < self.width else 0
        h = min(h, self.height - y) if y < self.height else 0
        if w > 0 and h > 0:
            self.fill_rect(x, y, w, h, color)

    def rotate(self, mode=0):
        self.write_cmd(0x36)

        if mode == 0:
            self.width = 128
            self.height = 160
            self.write_data([0x08])
        elif mode == 1:
            self.width = 160
            self.height = 128
            self.write_data([0xC8])
        elif mode == 2:
            self.width = 128
            self.height = 160
            self.write_data([0x78])
        elif mode == 3:
            self.width = 160
            self.height = 128
            self.write_data([0xA8])
