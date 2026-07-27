#!/usr/bin/env python3
"""Simple local render test for a 2x64x32 HUB75 chain."""

import os

from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

options = RGBMatrixOptions()
options.rows = 32
options.cols = 64
options.chain_length = 2
options.hardware_mapping = "adafruit-hat"
options.gpio_slowdown = int(os.environ.get("GPIO_SLOWDOWN", "2"))
options.brightness = int(os.environ.get("BRIGHTNESS", "45"))

matrix = RGBMatrix(options=options)
canvas = matrix.CreateFrameCanvas()

amber = graphics.Color(255, 150, 0)
red = graphics.Color(255, 30, 20)

font = graphics.Font()
font.LoadFont(
    os.environ.get(
        "FONT_PATH",
        "/home/john/rpi-rgb-led-matrix/fonts/6x10.bdf",
    )
)

canvas.Clear()
graphics.DrawText(canvas, font, 1, 9, red, "LIVE")
graphics.DrawText(canvas, font, 35, 9, amber, "JOHNS")
graphics.DrawText(canvas, font, 111, 9, amber, "11")
graphics.DrawText(canvas, font, 35, 19, amber, "COLLIN")
graphics.DrawText(canvas, font, 117, 19, amber, "8")
graphics.DrawText(canvas, font, 35, 30, amber, "PICKLEBALL OPEN")

matrix.SwapOnVSync(canvas)
input("Press Enter to exit...")
