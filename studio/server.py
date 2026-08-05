#!/usr/bin/env python3
from __future__ import annotations

import colorsys
import glob
import hashlib
import importlib.util
import json
import math
import random
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
CLI = ROOT / "rainy75ctl"
WEB = ROOT / "web"
FIRMWARE_ROOT = REPO_ROOT
RGB_CLIENT_PATH = FIRMWARE_ROOT / "reverse" / "tools" / "rainy75_rgb.py"
STOCK_IMAGE = FIRMWARE_ROOT / "reverse" / "firmware" / "firmware_ota.bin"
ENV_PATH = ROOT / ".env"

STOCK_EFFECTS = [
    "Off", "Wave", "Colour Cloud", "Vortex", "Mix Colour", "Breathe",
    "Light", "Slowly Off", "Stone", "Laser", "Starry", "Flowers Open",
    "Traverse", "Wave Bar", "Meteor", "Rain", "Scan", "Trigger Colour",
    "Center Spread",
]

POSITION_ROWS = [
    list(range(0, 15)),
    list(range(15, 30)),
    list(range(30, 44)),
    list(range(44, 59)),
    list(range(59, 73)),
    list(range(73, 83)),
]


def load_rgb_client():
    if not RGB_CLIENT_PATH.exists():
        return None
    spec = importlib.util.spec_from_file_location("rainy75_zmk_rgb", RGB_CLIENT_PATH)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RGB_MODULE = load_rgb_client()


def run_cli(*args: str) -> str:
    if not CLI.exists():
        subprocess.run(["make"], cwd=ROOT, check=True, capture_output=True, text=True)
    proc = subprocess.run(
        [str(CLI), *args], cwd=ROOT, capture_output=True, text=True, timeout=5
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "rainy75ctl failed")
    return proc.stdout.strip()


def parse_stock_status(text: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "protocol": None,
        "brightness": 0,
        "effect": 0,
        "speed": 0,
        "h": 0,
        "s": 0,
        "firmware": "Stock VIA",
    }
    for line in text.splitlines():
        key, _, value = line.partition(":")
        value = value.strip()
        if key == "VIA protocol":
            result["protocol"] = int(value)
        elif key == "Brightness":
            result["brightness"] = int(value)
        elif key == "Effect":
            result["effect"] = int(value)
        elif key == "Speed":
            result["speed"] = int(value)
        elif key == "Color HSV":
            h, s = [int(part.strip()) for part in value.split(",")]
            result["h"], result["s"] = h, s
    effect = int(result["effect"])
    result["effectName"] = STOCK_EFFECTS[effect] if 0 <= effect < len(STOCK_EFFECTS) else "Unknown"
    return result


def parse_hex_color(value: str) -> tuple[int, int, int]:
    value = value.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError("Color must be #RRGGBB")
    try:
        return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))  # type: ignore[return-value]
    except ValueError as exc:
        raise ValueError("Color must be #RRGGBB") from exc


def scale_color(color: tuple[int, int, int], level: float) -> tuple[int, int, int]:
    level = max(0.0, min(1.0, level))
    return tuple(round(component * level) for component in color)  # type: ignore[return-value]


class ZmkController:
    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._client = None

    def _connect(self):
        if RGB_MODULE is None:
            raise RuntimeError("ZMK RGB client is unavailable")
        if self._client is None:
            self._client = RGB_MODULE.Rainy75()
        return self._client

    def close(self) -> None:
        with self._lock:
            if self._client is not None:
                try:
                    self._client.close()
                finally:
                    self._client = None

    def call(self, method: str, *args):
        with self._lock:
            client = self._connect()
            try:
                return getattr(client, method)(*args)
            except Exception:
                self.close()
                raise

    def info(self) -> dict[str, Any]:
        return dict(self.call("info"))

    def set_frame(self, frame: list[tuple[int, int, int]]) -> None:
        try:
            self.call("set_frame", frame)
        except Exception as first_error:
            # Compatibility with an earlier build of the open firmware that had
            # only incremental quads. It is slower, but keeps the Studio usable.
            try:
                self.call("set_positions", {index: color for index, color in enumerate(frame)})
            except Exception:
                raise first_error

    def fill(self, color: tuple[int, int, int]) -> None:
        self.call("fill", color)

    def clear(self) -> None:
        self.call("clear")

    def os_mode(self) -> str:
        return str(self.call("os_mode"))

    def set_os_mode(self, mode: str) -> str:
        return str(self.call("set_os_mode", mode))


ZMK = ZmkController()


def zmk_serial_candidates() -> list[str]:
    return sorted(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/ttyACM*"))


def detect_device() -> tuple[str, dict[str, Any], dict[str, Any]]:
    if zmk_serial_candidates():
        try:
            info = ZMK.info()
            device = {
                "firmware": "Open ZMK",
                "keys": int(info.get("n", 83)),
                "hostMode": bool(info.get("host", False)),
                "osMode": "windows" if bool(info.get("win", False)) else "macos",
                "serial": zmk_serial_candidates()[0],
            }
            capabilities = {
                "globalRGB": True,
                "builtInEffects": 12,
                "perKeyHardware": True,
                "customFrameStreaming": True,
                "hostOSMode": True,
                "reason": "Open firmware exposes an 83-position RGB framebuffer and OS modifier mode over SMP serial.",
            }
            return "zmk", device, capabilities
        except Exception:
            pass

    device = parse_stock_status(run_cli("status"))
    capabilities = {
        "globalRGB": True,
        "builtInEffects": 18,
        "perKeyHardware": False,
        "customFrameStreaming": False,
        "hostOSMode": False,
        "reason": "Stock firmware exposes only global VIA lighting values.",
    }
    return "stock", device, capabilities


def position_coordinates() -> list[tuple[float, float]]:
    coords = [(0.0, 0.0)] * 83
    for row_index, row in enumerate(POSITION_ROWS):
        denominator = max(1, len(row) - 1)
        for column_index, position in enumerate(row):
            coords[position] = (column_index / denominator, row_index / 5.0)
    return coords


COORDS = position_coordinates()

def hsv_rgb(hue: float, saturation: float = 1.0, value: float = 1.0) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(hue % 1.0, saturation, max(0.0, min(1.0, value)))
    return round(r * 255), round(g * 255), round(b * 255)


def animation_frame(
    kind: str,
    elapsed: float,
    base: tuple[int, int, int],
    speed: float,
    intensity: float,
    rng: random.Random | None = None,
) -> list[tuple[int, int, int]]:
    phase = elapsed * max(0.1, speed)
    intensity = max(0.0, min(1.0, intensity))
    rng = rng or random.Random(0)

    frame: list[tuple[int, int, int]] = []
    for position, (x, y) in enumerate(COORDS):
        if kind == "rainbow":
            color = hsv_rgb(x * 0.55 + y * 0.18 - phase * 0.08, 1.0, intensity)
        elif kind == "pulse":
            level = (0.16 + 0.84 * ((math.sin(phase * 2.2) + 1.0) / 2.0)) * intensity
            color = scale_color(base, level)
        elif kind == "scanner":
            center = (math.sin(phase * 1.6) + 1.0) / 2.0
            distance = abs(x - center)
            level = max(0.03, 1.0 - distance * 7.0) * intensity
            color = scale_color(base, level)
        elif kind == "spiral":
            dx, dy = x - 0.5, y - 0.5
            angle = math.atan2(dy, dx) / (2 * math.pi)
            radius = math.hypot(dx, dy)
            level = (math.sin((angle + radius * 1.7 - phase * 0.12) * 2 * math.pi) + 1) / 2
            color = scale_color(base, (0.08 + level * 0.92) * intensity)
        elif kind == "rain":
            streak = math.sin(x * 37.0 + y * 11.0 - phase * 5.0 + position * 0.7)
            level = intensity * (1.0 if streak > 0.83 else max(0.02, (streak + 1.0) * 0.08))
            color = scale_color(base, level)
        elif kind == "fire":
            heat = 0.35 + 0.55 * (1.0 - y) + 0.18 * math.sin(x * 22 + phase * 4 + position)
            heat = max(0.0, min(1.0, heat * intensity))
            color = hsv_rgb(0.02 + 0.10 * (1.0 - heat), 1.0, heat)
        elif kind == "sparkle":
            sparkle = 1.0 if rng.random() < 0.055 * max(0.4, speed) else 0.035
            color = scale_color(base, sparkle * intensity)
        else:  # wave
            level = (math.sin(x * 9.0 + y * 5.5 - phase * 2.8) + 1.0) / 2.0
            color = scale_color(base, (0.06 + level * 0.94) * intensity)
        frame.append(color)
    return frame


class AnimationManager:
    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._stop: threading.Event | None = None
        self._thread: threading.Thread | None = None
        self.kind: str | None = None
        self.last_error: str | None = None
        self.fps = 0.0

    def stop(self, restore: bool = True) -> None:
        with self._guard:
            event, thread = self._stop, self._thread
            self._stop = None
            self._thread = None
            self.kind = None
        if event is not None:
            event.set()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=0.8)
        if restore:
            try:
                ZMK.clear()
            except Exception:
                pass

    def start(self, kind: str, color: tuple[int, int, int], speed: float, intensity: float) -> None:
        if kind not in {"wave", "rainbow", "pulse", "sparkle", "scanner", "rain", "fire", "spiral"}:
            raise ValueError("Unknown animation")
        ZMK.info()
        self.stop(restore=False)
        event = threading.Event()
        with self._guard:
            self._stop = event
            self.kind = kind
            self.last_error = None

        def worker() -> None:
            started = time.monotonic()
            frames = 0
            measured_at = started
            rng = random.Random()
            target_period = 1.0 / 20.0
            try:
                while not event.is_set():
                    frame_started = time.monotonic()
                    frame = animation_frame(
                        kind, frame_started - started, color, speed, intensity, rng
                    )
                    ZMK.set_frame(frame)
                    frames += 1
                    if frame_started - measured_at >= 1.0:
                        self.fps = frames / (frame_started - measured_at)
                        frames = 0
                        measured_at = frame_started
                    remaining = target_period - (time.monotonic() - frame_started)
                    if remaining > 0:
                        event.wait(remaining)
            except Exception as exc:
                self.last_error = str(exc)
            finally:
                with self._guard:
                    if self._stop is event:
                        self._stop = None
                        self._thread = None
                        self.kind = None

        thread = threading.Thread(target=worker, name="rainy75-animation", daemon=True)
        with self._guard:
            self._thread = thread
        thread.start()

    def status(self) -> dict[str, Any]:
        return {
            "running": self.kind is not None,
            "kind": self.kind,
            "fps": round(self.fps, 1),
            "error": self.last_error,
        }


ANIMATIONS = AnimationManager()


GITHUB_DIGITS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}

# Five physical rows with ten reasonably aligned keys each. They form a 10x5
# pixel display for one or two decimal digits.
GITHUB_DISPLAY_ROWS = (
    tuple(range(1, 11)),
    tuple(range(16, 26)),
    tuple(range(31, 41)),
    tuple(range(45, 55)),
    tuple(range(61, 71)),
)

# Five regular keyboard rows, each with exactly seven similarly sized day keys.
# Every row is one Monday-to-Sunday calendar week; the top row is oldest and
# the fifth row is current. The irregular bottom modifier/space row stays dark.
GITHUB_WEEK_ROWS = (
    (1, 2, 3, 4, 5, 6, 7),
    (16, 17, 18, 19, 20, 21, 22),
    (31, 32, 33, 34, 35, 36, 37),
    (45, 46, 47, 48, 49, 50, 51),
    (61, 62, 63, 64, 65, 66, 67),
)
GITHUB_HEATMAP_POSITIONS = tuple(position for row in GITHUB_WEEK_ROWS for position in row)
# High-contrast, color-vision-deficiency-friendly scale. The levels differ
# in both hue and luminance, rather than relying on similar green shades.
GITHUB_LEVEL_COLORS = {
    "NONE": (0, 0, 0),
    "FIRST_QUARTILE": (0, 42, 180),
    "SECOND_QUARTILE": (0, 150, 255),
    "THIRD_QUARTILE": (255, 190, 0),
    "FOURTH_QUARTILE": (255, 255, 255),
}


def reconcile_github_today(
    days: list[dict[str, Any]], today_date: str, commits_today: int
) -> list[dict[str, Any]]:
    """Keep today's calendar cell visible while GitHub's calendar cache catches up."""
    minimum = max(0, int(commits_today))
    if minimum == 0:
        return days
    reconciled: list[dict[str, Any]] = []
    for item in days:
        day = dict(item)
        if str(day.get("date", "")) == today_date:
            current = max(0, int(day.get("count", 0)))
            if current < minimum:
                day["count"] = minimum
            if str(day.get("level", "NONE")) == "NONE":
                day["level"] = "FIRST_QUARTILE"
        reconciled.append(day)
    return reconciled


def load_env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    if not ENV_PATH.exists():
        return values
    for raw_line in ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        values[key] = value
    return values


def github_count_frame(count: int, color: tuple[int, int, int] = (57, 211, 83)) -> list[tuple[int, int, int]]:
    frame = [(0, 0, 0)] * 83
    shown = min(99, max(0, int(count)))
    text = str(shown)
    offsets = (3,) if len(text) == 1 else (1, 6)
    for digit, offset in zip(text, offsets):
        for row_index, pattern in enumerate(GITHUB_DIGITS[digit]):
            for column_index, enabled in enumerate(pattern):
                if enabled == "1":
                    frame[GITHUB_DISPLAY_ROWS[row_index][offset + column_index]] = color
    if count > 99:
        frame[14] = (255, 184, 48)
    return frame


def github_five_week_grid(days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dated: dict[str, dict[str, Any]] = {}
    parsed_dates = []
    for item in days:
        raw_date = str(item.get("date", ""))
        try:
            parsed = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            continue
        dated[raw_date] = item
        parsed_dates.append(parsed)
    if not parsed_dates:
        return []

    latest = max(parsed_dates)
    start = latest - timedelta(days=latest.weekday() + 28)
    result: list[dict[str, Any]] = []
    for index in range(35):
        current = start + timedelta(days=index)
        raw_date = current.isoformat()
        source = dated.get(raw_date)
        if source is None:
            source = {
                "date": raw_date,
                "count": 0,
                "level": "NONE",
                "weekday": (current.weekday() + 1) % 7,
                "future": current > latest,
            }
        else:
            source = {**source, "future": False}
        result.append(source)
    return result


def github_heatmap_frame(
    days: list[dict[str, Any]], *, already_aligned: bool = False
) -> list[tuple[int, int, int]]:
    frame = [(0, 0, 0)] * 83
    visible = days if already_aligned else github_five_week_grid(days)
    for index, day in enumerate(visible[:len(GITHUB_HEATMAP_POSITIONS)]):
        position = GITHUB_HEATMAP_POSITIONS[index]
        level = str(day.get("level", "NONE"))
        frame[position] = GITHUB_LEVEL_COLORS.get(level, (0, 0, 0))
    return frame


def github_year_pages(days: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    dated: dict[str, dict[str, Any]] = {}
    parsed_dates = []
    for item in days:
        raw_date = str(item.get("date", ""))
        try:
            parsed = datetime.strptime(raw_date, "%Y-%m-%d").date()
        except ValueError:
            continue
        dated[raw_date] = item
        parsed_dates.append(parsed)
    if not parsed_dates:
        return [[]]

    first = min(parsed_dates)
    last = max(parsed_dates)
    cursor = first - timedelta(days=first.weekday())
    pages: list[list[dict[str, Any]]] = []
    while cursor <= last:
        page: list[dict[str, Any]] = []
        for index in range(35):
            current = cursor + timedelta(days=index)
            raw_date = current.isoformat()
            page.append(dated.get(raw_date, {
                "date": raw_date,
                "count": 0,
                "level": "NONE",
                "weekday": (current.weekday() + 1) % 7,
                "future": current > last,
            }))
        pages.append(page)
        cursor += timedelta(days=35)
    return pages


def fetch_github_commits_today() -> dict[str, Any]:
    env = load_env_file()
    token = env.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Add GITHUB_TOKEN to .env")

    now = datetime.now().astimezone()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    year_start = (now - timedelta(days=365)).replace(hour=0, minute=0, second=0, microsecond=0)
    query = """
      query Rainy75Contributions($todayFrom: DateTime!, $to: DateTime!) {
        viewer {
          login
          today: contributionsCollection(from: $todayFrom, to: $to) {
            totalCommitContributions
          }
          year: contributionsCollection {
            contributionCalendar {
              totalContributions
              weeks {
                contributionDays {
                  date
                  contributionCount
                  contributionLevel
                  weekday
                }
              }
            }
          }
        }
        rateLimit { remaining resetAt }
      }
    """ + f"\n# request-id: {time.time_ns()}"
    payload = json.dumps({
        "query": query,
        "variables": {
            "todayFrom": today_start.isoformat(),
            "to": now.isoformat(),
        },
    }).encode()
    request = Request(
        f"https://api.github.com/graphql?rainy75_request={time.time_ns()}",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "Rainy75-Studio",
            "Cache-Control": "no-cache, no-store, max-age=0",
            "Pragma": "no-cache",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            result = json.load(response)
    except HTTPError as exc:
        detail = exc.read().decode(errors="replace")[:400]
        raise RuntimeError(f"GitHub API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"GitHub API connection failed: {exc.reason}") from exc

    if result.get("errors"):
        message = result["errors"][0].get("message", "GraphQL request failed")
        raise RuntimeError(f"GitHub API: {message}")
    viewer = result.get("data", {}).get("viewer") or {}
    today = viewer.get("today") or {}
    year = viewer.get("year") or {}
    calendar = year.get("contributionCalendar") or {}
    rate = result.get("data", {}).get("rateLimit") or {}

    days: list[dict[str, Any]] = []
    for week_index, week in enumerate(calendar.get("weeks") or []):
        for day in week.get("contributionDays") or []:
            days.append({
                "date": day.get("date"),
                "count": int(day.get("contributionCount", 0)),
                "level": day.get("contributionLevel", "NONE"),
                "weekday": int(day.get("weekday", 0)),
                "week": week_index,
            })
    days.sort(key=lambda item: str(item.get("date", "")))
    commits_today = int(today.get("totalCommitContributions", 0))
    days = reconcile_github_today(days, now.date().isoformat(), commits_today)

    return {
        "username": viewer.get("login"),
        "commitsToday": commits_today,
        "yearContributions": int(calendar.get("totalContributions", 0)),
        "days": days,
        "periodStart": year_start.isoformat(),
        "updatedAt": now.isoformat(),
        "rateRemaining": rate.get("remaining"),
        "rateResetAt": rate.get("resetAt"),
    }


class GitHubCommitMonitor:
    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._stop: threading.Event | None = None
        self._thread: threading.Thread | None = None
        self.live = False
        self.display_mode = "count"
        self.data: dict[str, Any] = {}
        self.last_error: str | None = None

    def poll_seconds(self) -> int:
        raw = load_env_file().get("GITHUB_POLL_SECONDS", "300")
        try:
            return max(60, min(3600, int(raw)))
        except ValueError:
            return 300

    def page_seconds(self) -> float:
        raw = load_env_file().get("GITHUB_PAGE_SECONDS", "2.5")
        try:
            return max(0.8, min(10.0, float(raw)))
        except ValueError:
            return 2.5

    def display(self, data: dict[str, Any], mode: str) -> None:
        if mode == "count":
            ZMK.set_frame(github_count_frame(data["commitsToday"]))
        elif mode == "heatmap":
            ZMK.set_frame(github_heatmap_frame(data.get("days") or []))
        else:
            raise ValueError("view must be count or heatmap")

    def refresh(self, display: bool = False, mode: str = "count") -> dict[str, Any]:
        data = fetch_github_commits_today()
        if display:
            self.display(data, mode)
        with self._guard:
            self.data = data
            self.last_error = None
            self.display_mode = mode
        return data

    def stop(self, restore: bool = True) -> None:
        with self._guard:
            event, thread = self._stop, self._thread
            self._stop = None
            self._thread = None
            self.live = False
        if event is not None:
            event.set()
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.0)
        if restore:
            try:
                ZMK.clear()
            except Exception:
                pass

    def show_once(self, mode: str = "count") -> dict[str, Any]:
        if mode not in {"count", "heatmap"}:
            raise ValueError("view must be count or heatmap")
        self.stop(restore=False)
        ANIMATIONS.stop(restore=False)
        ZMK.info()
        return self.refresh(display=True, mode=mode)

    def start(self, mode: str = "heatmap") -> None:
        if mode not in {"count", "heatmap", "year"}:
            raise ValueError("view must be count, heatmap, or year")
        self.stop(restore=False)
        ANIMATIONS.stop(restore=False)
        ZMK.info()
        event = threading.Event()
        with self._guard:
            self._stop = event
            self.live = True
            self.display_mode = mode
            self.last_error = None

        def worker() -> None:
            try:
                while not event.is_set():
                    try:
                        data = fetch_github_commits_today()
                        with self._guard:
                            self.data = data
                            self.last_error = None
                        if mode == "year":
                            pages = github_year_pages(data.get("days") or [])
                            cycle_deadline = time.monotonic() + self.poll_seconds()
                            while not event.is_set() and time.monotonic() < cycle_deadline:
                                for page in pages:
                                    if event.is_set() or time.monotonic() >= cycle_deadline:
                                        break
                                    ZMK.set_frame(github_heatmap_frame(page, already_aligned=True))
                                    event.wait(self.page_seconds())
                        else:
                            self.display(data, mode)
                            event.wait(self.poll_seconds())
                    except Exception as exc:
                        with self._guard:
                            self.last_error = str(exc)
                        event.wait(min(60, self.poll_seconds()))
            finally:
                with self._guard:
                    if self._stop is event:
                        self._stop = None
                        self._thread = None
                        self.live = False

        thread = threading.Thread(target=worker, name="rainy75-github", daemon=True)
        with self._guard:
            self._thread = thread
        thread.start()

    def status(self) -> dict[str, Any]:
        env = load_env_file()
        with self._guard:
            return {
                "configured": bool(env.get("GITHUB_TOKEN", "").strip()),
                "live": self.live,
                "displayMode": self.display_mode,
                "pollSeconds": self.poll_seconds(),
                "pageSeconds": self.page_seconds(),
                "error": self.last_error,
                **self.data,
            }


GITHUB = GitHubCommitMonitor()


def sha256(path: Path) -> str | None:
    if not path.exists():
        return None
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def command_ok(command: list[str]) -> bool:
    try:
        return subprocess.run(command, capture_output=True, timeout=8).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def usb_snapshot() -> str:
    try:
        proc = subprocess.run(
            ["system_profiler", "SPUSBDataType"], capture_output=True, text=True, timeout=15
        )
        text = proc.stdout.lower()
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    if "0x615e" in text and "0x1d50" in text:
        return "zmk"
    if "0x5055" in text and "0x320f" in text:
        return "stock-wired"
    if "0x5088" in text and "0x320f" in text:
        return "stock-2.4g"
    return "not-detected"


def firmware_preflight() -> dict[str, Any]:
    branch = None
    commit = None
    if (FIRMWARE_ROOT / ".git").exists():
        try:
            branch = subprocess.check_output(
                ["git", "branch", "--show-current"], cwd=FIRMWARE_ROOT, text=True, timeout=3
            ).strip()
            commit = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"], cwd=FIRMWARE_ROOT, text=True, timeout=3
            ).strip()
        except (OSError, subprocess.SubprocessError):
            pass
    ansi_combined = FIRMWARE_ROOT / "dist" / "ansi" / "combined.bin"
    ansi_bridge = FIRMWARE_ROOT / "dist" / "ansi" / "bridge_ota.bin"
    iso_combined = FIRMWARE_ROOT / "dist" / "iso" / "combined.bin"
    iso_bridge = FIRMWARE_ROOT / "dist" / "iso" / "bridge_ota.bin"
    usb_mode = usb_snapshot()
    return {
        "source": (FIRMWARE_ROOT / "zmk" / "src" / "rainy_rgb" / "engine.c").exists(),
        "branch": branch,
        "commit": commit,
        "stockBackup": STOCK_IMAGE.exists(),
        "stockBackupBytes": STOCK_IMAGE.stat().st_size if STOCK_IMAGE.exists() else 0,
        "stockBackupSha256": sha256(STOCK_IMAGE),
        "ansiBuild": ansi_combined.exists() and ansi_bridge.exists(),
        "ansiBuildSha256": sha256(ansi_combined),
        "isoBuild": iso_combined.exists() and iso_bridge.exists(),
        "isoBuildSha256": sha256(iso_combined),
        "bridgeBuild": ansi_bridge.exists() or iso_bridge.exists(),
        "dockerReady": command_ok(["docker", "info"]),
        "usbMode": usb_mode,
        "safeToFlash": STOCK_IMAGE.exists()
        and ((ansi_combined.exists() and ansi_bridge.exists())
             or (iso_combined.exists() and iso_bridge.exists()))
        and usb_mode == "stock-wired",
    }


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(WEB), **kwargs)

    def log_message(self, message: str, *args) -> None:
        print("[web]", message % args)

    def json_response(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        value = json.loads(self.rfile.read(length) or b"{}")
        if not isinstance(value, dict):
            raise ValueError("JSON object required")
        return value

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/status":
            try:
                mode, device, capabilities = detect_device()
                self.json_response(200, {
                    "ok": True,
                    "mode": mode,
                    "device": device,
                    "capabilities": capabilities,
                    "animation": ANIMATIONS.status(),
                })
            except Exception as exc:
                self.json_response(503, {"ok": False, "error": str(exc)})
            return
        if path == "/api/animation/status":
            self.json_response(200, {"ok": True, **ANIMATIONS.status()})
            return
        if path == "/api/github/status":
            self.json_response(200, {"ok": True, **GITHUB.status()})
            return
        if path == "/api/firmware/preflight":
            self.json_response(200, {"ok": True, "preflight": firmware_preflight()})
            return
        super().do_GET()

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            data = self.read_json()
            mode, _, capabilities = detect_device()

            if path == "/api/github/refresh":
                result = GITHUB.refresh(display=False)
                self.json_response(200, {"ok": True, **GITHUB.status(), **result})
                return

            if path == "/api/github/display":
                if mode != "zmk" or not capabilities.get("perKeyHardware", False):
                    self.json_response(409, {"ok": False, "error": "Open ZMK is required."})
                    return
                live = bool(data.get("live", False))
                view = str(data.get("view", "heatmap" if live else "count")).strip().lower()
                if live:
                    GITHUB.start(view)
                    deadline = time.monotonic() + 18
                    while time.monotonic() < deadline:
                        status = GITHUB.status()
                        if status.get("updatedAt") or status.get("error"):
                            break
                        time.sleep(0.05)
                    status = GITHUB.status()
                    if status.get("error"):
                        raise RuntimeError(str(status["error"]))
                    self.json_response(200, {"ok": True, **status})
                else:
                    result = GITHUB.show_once(view)
                    self.json_response(200, {"ok": True, **GITHUB.status(), **result})
                return

            if path == "/api/github/stop":
                GITHUB.stop(restore=bool(data.get("restore", True)))
                self.json_response(200, {"ok": True, **GITHUB.status()})
                return

            if path == "/api/global":
                color = parse_hex_color(str(data.get("color", "#7C3AED")))
                if mode == "zmk":
                    GITHUB.stop(restore=False)
                    ANIMATIONS.stop(restore=False)
                    brightness = max(0, min(255, int(data.get("brightness", 200))))
                    ZMK.fill(scale_color(color, brightness / 255.0))
                    self.json_response(200, {"ok": True, "mode": mode})
                    return
                brightness = max(0, min(9, int(data.get("brightness", 7))))
                effect = max(0, min(18, int(data.get("effect", 1))))
                speed = max(0, min(4, int(data.get("speed", 2))))
                run_cli("color", str(data.get("color", "#7C3AED")))
                run_cli("brightness", str(brightness))
                run_cli("effect", str(effect))
                run_cli("speed", str(speed))
                self.json_response(200, {"ok": True, "mode": mode, "device": parse_stock_status(run_cli("status"))})
                return

            if path == "/api/os-mode":
                if mode != "zmk" or not capabilities.get("hostOSMode", False):
                    self.json_response(409, {
                        "ok": False,
                        "code": "FIRMWARE_UNSUPPORTED",
                        "error": "OS mode switching requires the current open ZMK firmware.",
                    })
                    return
                requested = str(data.get("mode", "")).strip().lower()
                if requested not in {"macos", "windows"}:
                    raise ValueError("mode must be macos or windows")
                active = ZMK.set_os_mode(requested)
                self.json_response(200, {"ok": True, "mode": active})
                return

            if path == "/api/power":
                on = bool(data.get("on"))
                if mode == "zmk":
                    GITHUB.stop(restore=False)
                    ANIMATIONS.stop(restore=False)
                    if on:
                        ZMK.clear()
                    else:
                        ZMK.fill((0, 0, 0))
                else:
                    run_cli("on" if on else "off")
                self.json_response(200, {"ok": True})
                return

            if path == "/api/per-key":
                if not capabilities["perKeyHardware"]:
                    self.json_response(409, {
                        "ok": False,
                        "code": "FIRMWARE_UNSUPPORTED",
                        "error": "Install the open ZMK firmware before sending per-key colors.",
                    })
                    return
                keys = data.get("keys", {})
                if not isinstance(keys, dict):
                    raise ValueError("keys must be an object")
                frame = [(0, 0, 0) for _ in range(83)]
                for raw_position, raw_color in keys.items():
                    position = int(raw_position)
                    if not 0 <= position <= 82:
                        raise ValueError(f"Position {position} is outside 0...82")
                    frame[position] = parse_hex_color(str(raw_color))
                GITHUB.stop(restore=False)
                ANIMATIONS.stop(restore=False)
                ZMK.set_frame(frame)
                self.json_response(200, {"ok": True, "positions": len(keys)})
                return

            if path == "/api/animation/start":
                if not capabilities["customFrameStreaming"]:
                    self.json_response(409, {
                        "ok": False,
                        "code": "FIRMWARE_UNSUPPORTED",
                        "error": "Install the open ZMK firmware before streaming custom animations.",
                    })
                    return
                GITHUB.stop(restore=False)
                kind = str(data.get("kind", "wave"))
                color = parse_hex_color(str(data.get("color", "#7C3AED")))
                speed = max(0.2, min(10.0, float(data.get("speed", 3))))
                intensity = max(0.05, min(1.0, float(data.get("intensity", 1.0))))
                ANIMATIONS.start(kind, color, speed, intensity)
                self.json_response(200, {"ok": True, **ANIMATIONS.status()})
                return

            if path == "/api/animation/stop":
                ANIMATIONS.stop(restore=bool(data.get("restore", True)))
                self.json_response(200, {"ok": True, **ANIMATIONS.status()})
                return

            self.json_response(404, {"ok": False, "error": "Unknown endpoint"})
        except Exception as exc:
            self.json_response(400, {"ok": False, "error": str(exc)})


def main() -> None:
    host, port = "127.0.0.1", 7575
    print(f"Rainy75 Studio: http://{host}:{port}")
    print("Keep this terminal open. Close VIA while using stock firmware.")
    server = ThreadingHTTPServer((host, port), Handler)
    try:
        server.serve_forever()
    finally:
        GITHUB.stop(restore=False)
        ANIMATIONS.stop(restore=False)
        ZMK.close()


if __name__ == "__main__":
    main()
