# ST7735S 1.8寸TFT屏幕驱动文档

## 概述

ST7735S是一款支持RGB565格式的1.8寸TFT LCD屏幕驱动，专为ESP32S3与MicroPython平台设计。该驱动采用硬件SPI接口通信，并针对内存使用进行了优化，支持DMA传输以提升显示性能。

**版本**: 2.1

**主要特性**:
- 硬件SPI通信（最高40MHz）
- DMA缓冲区优化
- RGB565颜色格式支持
- 多种显示旋转模式
- 硬件复位支持

---

## 硬件连接

### 引脚定义

| 引脚名称 | 默认GPIO | 功能说明 |
|---------|---------|---------|
| DC | 2 | 数据/命令选择引脚 |
| CS | 10 | 片选引脚 |
| RST | 1 | 复位引脚 |
| SCL | 4 | SPI时钟引脚 |
| SDA | 3 | SPI数据引脚 |
| BL | None | 背光控制引脚（可选）|

### 电路连接图

```
ESP32S3              ST7735S屏幕
--------             -----------
GPIO2  ──────────── DC
GPIO10 ──────────── CS
GPIO1  ──────────── RST
GPIO4  ──────────── SCL (SCK)
GPIO3  ──────────── SDA (MOSI)
3.3V   ──────────── VCC
GND    ──────────── GND
GPIOx  ──────────── BL (背光，可选)
```

---

## 类初始化

### 构造函数

```python
ST7735S(dc=2, cs=10, rst=1, scl=4, sda=3, bl=None, use_dma=True)
```

### 参数说明

| 参数 | 类型 | 默认值 | 说明 |
|-----|------|-------|------|
| dc | int | 2 | 数据/命令引脚 GPIO编号 |
| cs | int | 10 | 片选引脚 GPIO编号 |
| rst | int | 1 | 复位引脚 GPIO编号 |
| scl | int | 4 | SPI时钟引脚 GPIO编号 |
| sda | int | 3 | SPI数据引脚 GPIO编号 |
| bl | int | None | 背光控制引脚（None表示不使用）|
| use_dma | bool | True | 是否启用DMA传输 |

### 屏幕参数

- **分辨率**: 128 x 160 像素
- **颜色格式**: RGB565（16位）
- **SPI速率**: 40MHz

---

## 核心方法

### 显示控制

#### reset()
执行硬件复位，重置屏幕到初始状态。

```python
lcd.reset()
```

**执行过程**:
1. RST引脚拉低，保持50ms
2. RST引脚拉高，保持50ms

---

#### init()
初始化屏幕寄存器配置，执行完整的显示初始化序列。

```python
lcd.init()
```

**寄存器配置说明**:

| 寄存器 | 命令 | 配置值 | 功能描述 |
|-------|------|-------|---------|
| SWRESET | 0x01 | - | 软件复位，等待120ms |
| SLPOUT | 0x11 | - | 退出睡眠模式，等待120ms |
| INVON | 0x21 | - | 开启显示反转 |
| FRMCTR1 | 0xB1 | [0x00, 0x1F, 0x1F] | 帧率控制（正常模式）|
| FRMCTR2 | 0xB2 | [0x00, 0x1F, 0x1F] | 帧率控制（空闲模式）|
| FRMCTR3 | 0xB3 | [0x00, 0x1F, 0x1F, 0x00, 0x1F, 0x1F] | 帧率控制（部分模式）|
| INVCTR | 0xB4 | [0x07] | 显示反转控制 |
| PWCTR1 | 0xC0 | [0xA2, 0x02, 0x84] | 电源控制1 |
| PWCTR2 | 0xC1 | [0xC5] | 电源控制2 |
| PWCTR3 | 0xC2 | [0x0D, 0x00] | 电源控制3 |
| PWCTR4 | 0xC3 | [0x8D, 0x2A] | 电源控制4 |
| PWCTR5 | 0xC4 | [0x8D, 0xEE] | 电源控制5 |
| VMCTR1 | 0xC5 | [0x0D] | VCOM控制1 |
| GAMSET | 0xE0 | 16字节 | Gamma曲线上调 |
| GAMSET | 0xE1 | 16字节 | Gamma曲线下调 |
| COLMOD | 0x3A | [0x05] | 颜色模式（RGB565）|
| MADCTL | 0x36 | [0x08] | 内存访问控制 |
| DISON | 0x29 | - | 开启显示，等待120ms |

---

### 通信方法

#### write_cmd(cmd)
发送命令到屏幕。

```python
lcd.write_cmd(0x2A)  # 设置列地址
```

**参数**:
- `cmd`: 命令字节（0x00-0xFF）

**执行流程**:
1. CS引脚拉低
2. DC引脚拉低（命令模式）
3. 通过SPI发送命令
4. CS引脚拉高

---

#### write_data(data)
发送数据到屏幕。

```python
lcd.write_data([0x00, 0x2A])  # 发送列地址数据
```

**参数**:
- `data`: 单字节整数或字节数组

**执行流程**:
1. CS引脚拉低
2. DC引脚拉高（数据模式）
3. 通过SPI发送数据
4. CS引脚拉高

---

#### write_data_dma(data)
使用DMA方式发送数据（批量传输优化）。

```python
lcd.write_data_dma(large_buffer)
```

---

#### write_data_fast(data)
快速发送数据（不管理CS引脚）。

```python
lcd.write_data_fast(scanline_data)
```

**注意**: 使用此方法前需手动设置CS和DC引脚状态。

---

### 显示区域设置

#### set_window(x0, y0, x1, y1)
设置显示窗口区域，后续数据将在此区域内绘制。

```python
lcd.set_window(0, 0, 127, 159)  # 设置全屏窗口
```

**参数**:
| 参数 | 说明 | 范围 |
|-----|------|------|
| x0 | 左上角X坐标 | 0-127 |
| y0 | 左上角Y坐标 | 0-159 |
| x1 | 右下角X坐标 | 0-127 |
| y1 | 右下角Y坐标 | 0-159 |

**对应寄存器**:
- `0x2A`: 列地址设置（CASET）
- `0x2B`: 行地址设置（RASET）
- `0x2C`: 开始写入内存（RAMWR）

---

### 绘图方法

#### clear(color=0x0000)
使用指定颜色清屏。

```python
lcd.clear()           # 清屏为黑色
lcd.clear(0xFFFF)     # 清屏为白色
```

**参数**:
- `color`: RGB565颜色值，默认黑色

---

#### fill(color)
填充整个屏幕为指定颜色（clear的别名）。

```python
lcd.fill(0xF800)  # 红色全屏
```

---

#### fill_rect(x, y, w, h, color)
绘制填充矩形。

```python
lcd.fill_rect(10, 20, 50, 30, 0x07E0)  # 绿色矩形
```

**参数**:
| 参数 | 说明 | 范围 |
|-----|------|------|
| x | 矩形左上角X坐标 | 0-127 |
| y | 矩形左上角Y坐标 | 0-159 |
| w | 矩形宽度 | >0 |
| h | 矩形高度 | >0 |
| color | 填充颜色 | RGB565 |

**边界处理**: 自动裁剪超出的绘制区域

---

#### draw_point(x, y, color)
绘制单个像素点。

```python
lcd.draw_point(64, 80, 0xFFFF)  # 在中心绘制白色点
```

**参数**:
| 参数 | 说明 | 范围 |
|-----|------|------|
| x | 像素X坐标 | 0-127 |
| y | 像素Y坐标 | 0-159 |
| color | 像素颜色 | RGB565 |

---

#### draw_rect(x, y, w, h, color)
绘制矩形边框（调用fill_rect实现填充矩形）。

```python
lcd.draw_rect(0, 0, 100, 50, 0x001F)  # 蓝色矩形边框
```

---

#### show_image(image, x=0, y=0, w=None, h=None)
显示图像数据。

```python
lcd.show_image(image_data, 0, 0, 128, 160)  # 显示全屏图像
```

**参数**:
| 参数 | 说明 | 默认值 |
|-----|------|-------|
| image | 图像字节数据（RGB565格式）| 必需 |
| x | 显示位置X坐标 | 0 |
| y | 显示位置Y坐标 | 0 |
| w | 图像宽度 | 全屏宽度 |
| h | 图像高度 | 全屏高度 |

**图像格式要求**: 连续的RGB565像素数据，每像素2字节

---

### 显示旋转

#### rotate(mode=0)
设置屏幕显示旋转方向。

```python
lcd.rotate(0)  # 正常方向
lcd.rotate(1)  # 旋转90度
lcd.rotate(2)  # 旋转180度
lcd.rotate(3)  # 旋转270度
```

**旋转模式对照表**:

| 模式 | 旋转角度 | 宽度 | 高度 | MADCTL值 |
|-----|---------|------|------|----------|
| 0 | 0° | 128 | 160 | 0x08 |
| 1 | 90° | 160 | 128 | 0xC8 |
| 2 | 180° | 128 | 160 | 0x78 |
| 3 | 270° | 160 | 128 | 0xA8 |

---

### 工具方法

#### fix_color(color)
修正颜色字节顺序（ST7735S特定的字节序处理）。

```python
corrected = lcd.fix_color(0xF800)  # 修正红色
```

**处理逻辑**:
1. 从RGB565格式提取R、G、B分量
2. 交换高字节和低字节
3. 返回修正后的16位颜色值

---

## 颜色格式

### RGB565说明

RGB565使用16位（2字节）表示一个颜色：
- R（红色）: 5位 (bit11-bit15)
- G（绿色）: 6位 (bit5-bit10)
- B（蓝色）: 5位 (bit0-bit4)

### 常用颜色对照表

| 颜色名称 | RGB565值 | R值 | G值 | B值 |
|---------|----------|-----|-----|-----|
| 黑色 | 0x0000 | 0 | 0 | 0 |
| 白色 | 0xFFFF | 31 | 63 | 31 |
| 红色 | 0xF800 | 31 | 0 | 0 |
| 绿色 | 0x07E0 | 0 | 63 | 0 |
| 蓝色 | 0x001F | 0 | 0 | 31 |
| 黄色 | 0xFFE0 | 31 | 63 | 0 |
| 青色 | 0xF81F | 31 | 0 | 31 |
| 紫色 | 0x07FF | 0 | 63 | 31 |
| 灰色 | 0x8410 | 16 | 32 | 16 |
| 橙色 | 0xFC00 | 31 | 24 | 0 |

### 颜色转换公式

```
RGB565 = ((R >> 3) << 11) | ((G >> 2) << 5) | (B >> 3)
```

---

## 完整使用示例

### 基础示例

```python
from st7735s import ST7735S
import time

# 初始化屏幕
lcd = ST7735S(dc=2, cs=10, rst=1, scl=4, sda=3)

# 清屏为黑色
lcd.clear(0x0000)

# 绘制红色矩形
lcd.fill_rect(10, 10, 50, 50, 0xF800)

# 绘制绿色圆形（使用多个点近似）
for angle in range(360):
    import math
    x = 80 + int(25 * math.cos(angle * math.pi / 180))
    y = 80 + int(25 * math.sin(angle * math.pi / 180))
    lcd.draw_point(x, y, 0x07E0)

time.sleep(1)

# 旋转屏幕90度
lcd.rotate(1)

# 在旋转后的屏幕上绘制
lcd.fill_rect(10, 10, 50, 50, 0x001F)

# 清屏
lcd.clear()
```

### 显示图像示例

```python
from st7735s import ST7735S

lcd = ST7735S(dc=2, cs=10, rst=1, scl=4, sda=3)

# 假设有128x160的RGB565图像数据
image_data = bytes(128 * 160 * 2)

# 显示图像
lcd.show_image(image_data, 0, 0, 128, 160)

# 显示部分图像
lcd.show_image(image_data[0:50*50*2], 40, 55, 50, 50)
```

### 多屏幕旋转动画示例

```python
from st7735s import ST7735S
import time

lcd = ST7735S(dc=2, cs=10, rst=1, scl=4, sda=3)

colors = [0xF800, 0x07E0, 0x001F, 0xFFE0]  # 红、绿、蓝、黄

for i in range(20):
    lcd.rotate(i % 4)
    lcd.fill(colors[i % 4])
    time.sleep(0.5)
```

---

## 内存管理

### DMA缓冲区

驱动在初始化时预分配DMA缓冲区：
- **全尺寸**: 128 × 160 × 2 = 40,960字节
- **半尺寸备用**: 当内存不足时使用

### 内存优化建议

1. **小区域绘制**: 优先使用`fill_rect`而非频繁调用`clear`
2. **批量操作**: 减少单次像素绘制操作
3. **图像缓存**: 将常用图像数据存储在闪存中
4. **内存回收**: 适时调用`gc.collect()`进行垃圾回收

---

## 性能优化

### SPI时钟设置

```python
# 最高40MHz，适用于大多数ESP32S3
spi = machine.SPI(1, baudrate=40000000, ...)
```

### DMA使用建议

- 大面积填充或清屏时DMA效果明显
- 单像素绘制不建议使用DMA
- 图像显示推荐启用DMA

### 渲染优化

```python
# 不推荐：多次小矩形绘制
for i in range(100):
    lcd.fill_rect(i, i, 1, 1, color)

# 推荐：单次大面积绘制
lcd.fill_rect(0, 0, 100, 100, color)
```

---

## 故障排除

### 屏幕无显示

1. **检查连接**: 确认所有引脚连接正确
2. **检查电压**: 确认3.3V供电正常
3. **复位测试**: 手动复位RST引脚
4. **背光检查**: 确认BL引脚连接或设置正确

### 显示颜色异常

1. **字节序问题**: 使用`fix_color()`方法修正
2. **Gamma设置**: 检查init()中的Gamma参数
3. **颜色格式**: 确认图像数据为RGB565格式

### 刷新率低

1. **降低SPI速率**: 尝试20MHz
2. **启用DMA**: 设置`use_dma=True`
3. **减少重绘**: 合并多次绘制操作

### 内存不足

1. **减小DMA缓冲区**: 修改初始化代码
2. **及时释放内存**: 绘制完成后调用`gc.collect()`
3. **优化图像数据**: 压缩或缩小图像尺寸

---

## 寄存器参考

### 命令列表

| 命令 | 名称 | 描述 |
|-----|------|------|
| 0x01 | SWRESET | 软件复位 |
| 0x11 | SLPOUT | 退出睡眠模式 |
| 0x21 | INVON | 开启显示反转 |
| 0x29 | DISON | 开启显示 |
| 0x2A | CASET | 列地址设置 |
| 0x2B | RASET | 行地址设置 |
| 0x2C | RAMWR | 内存写入 |
| 0x36 | MADCTL | 内存访问控制 |
| 0x3A | COLMOD | 颜色模式设置 |
| 0xB1 | FRMCTR1 | 帧率控制1 |
| 0xB2 | FRMCTR2 | 帧率控制2 |
| 0xB3 | FRMCTR3 | 帧率控制3 |
| 0xB4 | INVCTR | 显示反转控制 |
| 0xC0 | PWCTR1 | 电源控制1 |
| 0xC1 | PWCTR2 | 电源控制2 |
| 0xC5 | VMCTR1 | VCOM控制1 |
| 0xE0 | GAMSET | Gamma设置（上）|
| 0xE1 | GAMSET | Gamma设置（下）|

---

## 版本历史

### v2.1
- 增加内存不足时的缓冲区缩减处理
- 优化DMA缓冲区管理
- 改进错误处理机制

### v2.0
- 重构SPI通信方法
- 增加快速写入方法
- 优化显示旋转实现

### v1.x
- 初始版本
- 基础显示功能支持
