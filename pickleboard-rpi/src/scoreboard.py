#!/usr/bin/env python3
"""Live pickleball departure-board scoreboard for Raspberry Pi + HUB75 panels."""

from __future__ import annotations

import logging
import os
import time
from typing import Any

import requests
from rgbmatrix import RGBMatrix, RGBMatrixOptions, graphics

API_URL = os.environ["PICKLEBALL_API_URL"]
API_KEY = os.environ["PICKLEBALL_API_KEY"]
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "15"))
FONT_PATH = os.environ.get(
    "FONT_PATH",
    "/home/john/rpi-rgb-led-matrix/fonts/6x10.bdf",
)

AMBER = graphics.Color(255, 150, 0)
RED = graphics.Color(255, 30, 20)

font = graphics.Font()
font.LoadFont(FONT_PATH)


def fetch_match() -> Any:
    """Fetch the current match payload from Pickleball API."""
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Accept": "application/json",
    }
    response = requests.get(API_URL, headers=headers, timeout=10)
    response.raise_for_status()
    return response.json()


def normalize_match(payload: Any) -> dict[str, str]:
    """Convert API-specific JSON into the tiny schema the display expects.

    IMPORTANT: Adapt this function to the exact endpoint/field names returned by
    the Pickleball API endpoint you are using. Keeping API mapping here means the
    renderer never needs to know about the upstream response shape.
    """
    match = payload.get("data", payload) if isinstance(payload, dict) else payload

    if not isinstance(match, dict):
        raise ValueError("Expected the API payload to contain a match object")

    players = match.get("players")
    if not isinstance(players, list) or len(players) < 2:
        raise ValueError("Expected at least two players in match['players']")

    def surname(player: dict[str, Any]) -> str:
        name = str(player.get("name", "PLAYER")).strip()
        return (name.split()[-1] if name else "PLAYER").upper()

    return {
        "status": str(match.get("status", "LIVE")).upper(),
        "player1": surname(players[0]),
        "player2": surname(players[1]),
        "score1": str(players[0].get("score", "")),
        "score2": str(players[1].get("score", "")),
        "event": str(match.get("event", "PICKLEBALL")).upper(),
        "round": str(match.get("round", "")).upper(),
    }


def create_matrix() -> RGBMatrix:
    """Create a 128x32 logical canvas from two chained 64x32 panels."""
    options = RGBMatrixOptions()
    options.rows = 32
    options.cols = 64
    options.chain_length = 2
    options.hardware_mapping = "adafruit-hat"
    options.gpio_slowdown = int(os.environ.get("GPIO_SLOWDOWN", "2"))
    options.brightness = int(os.environ.get("BRIGHTNESS", "45"))
    return RGBMatrix(options=options)


def compact_name(name: str, length: int = 11) -> str:
    clean = name.upper().strip()
    return clean if len(clean) <= length else clean[:length]


def render_message(
    matrix: RGBMatrix,
    line1: str,
    line2: str = "",
    colour=AMBER,
) -> None:
    canvas = matrix.CreateFrameCanvas()
    canvas.Clear()
    graphics.DrawText(canvas, font, 8, 14, colour, line1[:18])
    if line2:
        graphics.DrawText(canvas, font, 8, 26, colour, line2[:18])
    matrix.SwapOnVSync(canvas)


def render_match(matrix: RGBMatrix, match: dict[str, str]) -> None:
    canvas = matrix.CreateFrameCanvas()
    canvas.Clear()

    status = match["status"]
    status_colour = RED if status == "LIVE" else AMBER

    graphics.DrawText(canvas, font, 1, 9, status_colour, status[:5])
    graphics.DrawText(canvas, font, 35, 9, AMBER, compact_name(match["player1"]))
    graphics.DrawText(canvas, font, 111, 9, AMBER, match["score1"][:3])
    graphics.DrawText(canvas, font, 35, 19, AMBER, compact_name(match["player2"]))
    graphics.DrawText(canvas, font, 111, 19, AMBER, match["score2"][:3])

    footer = " · ".join(v for v in (match["event"], match["round"]) if v)
    graphics.DrawText(canvas, font, 1, 30, AMBER, footer[:21])

    matrix.SwapOnVSync(canvas)


def main() -> None:
    matrix = create_matrix()
    render_message(matrix, "CONNECTING...")

    while True:
        try:
            payload = fetch_match()

            if not payload:
                render_message(matrix, "NO LIVE MATCH", "CHECK BACK LATER")
            else:
                render_match(matrix, normalize_match(payload))

        except requests.RequestException:
            logging.exception("API request failed")
            render_message(matrix, "OFFLINE", "RETRYING...")
        except Exception:
            logging.exception("Unexpected scoreboard error")
            render_message(matrix, "ERROR", "CHECK LOGS")

        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    main()
