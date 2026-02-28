"""Pygame-based display utilities for the Raspberry Pi 7-inch Touch Display 2."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field


def _setup_display_env() -> None:
    """
    Ensure display environment variables are set for SSH sessions.

    When running via SSH on Raspberry Pi OS Bookworm (Wayland default), neither
    DISPLAY nor WAYLAND_DISPLAY is exported to the SSH environment.  This function
    auto-detects which display server is active and sets the required variables so
    that pygame / SDL2 can render to the connected physical display.

    Priority:
      1. Already set  — leave untouched (local session, or caller set them explicitly)
      2. Wayland      — set WAYLAND_DISPLAY + XDG_RUNTIME_DIR
      3. X11 fallback — set DISPLAY=:0
    """
    if "DISPLAY" in os.environ or "WAYLAND_DISPLAY" in os.environ:
        return

    uid = os.getuid()
    xdg = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{uid}")
    os.environ.setdefault("XDG_RUNTIME_DIR", xdg)

    if os.path.exists(f"{xdg}/wayland-0"):
        os.environ["WAYLAND_DISPLAY"] = "wayland-0"
    else:
        os.environ["DISPLAY"] = ":0"


_setup_display_env()

os.environ.setdefault("SDL_VIDEO_ALLOW_SCREENSAVER", "1")

import pygame  # noqa: E402  — must follow display env setup above

# Raspberry Pi 7-inch Touch Display 2 (v2) native resolution after 90° rotation
DISPLAY_WIDTH = 1280
DISPLAY_HEIGHT = 720

# Colour palette (dark theme)
COLOUR_BG = (18, 18, 24)
COLOUR_CARD = (30, 30, 42)
COLOUR_ACCENT = (99, 179, 237)
COLOUR_SUCCESS = (72, 199, 142)
COLOUR_WARNING = (246, 173, 85)
COLOUR_ERROR = (252, 129, 129)
COLOUR_TEXT = (226, 232, 240)
COLOUR_MUTED = (113, 128, 150)
COLOUR_WHITE = (255, 255, 255)


@dataclass
class Card:
    """A rounded-rectangle card with a title and value."""

    rect: pygame.Rect
    title: str
    value: str = ""
    unit: str = ""
    colour: tuple[int, int, int] = field(default_factory=lambda: COLOUR_ACCENT)
    icon: str = ""


class SensorDisplay:
    """
    Manages a full-screen pygame window for displaying sensor data.

    Designed for the Raspberry Pi 7-inch Touch Display 2 v2 (1280×720 after
    90° rotation).  All UI elements scale proportionally from the 800×480
    baseline so the class also works at other resolutions.

    Attributes:
        width, height  — actual framebuffer dimensions
        scale          — height / 480 (1.5 at 720 p)
        header_h       — pixel height of the top header bar
    """

    def __init__(
        self,
        title: str = "Sensor Dashboard",
        width: int = DISPLAY_WIDTH,
        height: int = DISPLAY_HEIGHT,
        fullscreen: bool = True,
    ) -> None:
        pygame.init()
        pygame.display.set_caption(title)

        if fullscreen:
            info = pygame.display.Info()
            width = info.current_w
            height = info.current_h

        flags = pygame.FULLSCREEN if fullscreen else 0
        self.screen = pygame.display.set_mode((width, height), flags)
        self.width, self.height = self.screen.get_size()
        self.title = title
        self.clock = pygame.time.Clock()
        self._running = True

        # UI scale relative to 800×480 baseline
        self.scale = self.height / 480
        self.header_h = int(50 * self.scale)

        self._font_large = pygame.font.SysFont("monospace", int(36 * self.scale), bold=True)
        self._font_medium = pygame.font.SysFont("monospace", int(24 * self.scale))
        self._font_small = pygame.font.SysFont("monospace", int(16 * self.scale))
        self._font_title = pygame.font.SysFont("monospace", int(20 * self.scale), bold=True)

    # ------------------------------------------------------------------
    # Primitives
    # ------------------------------------------------------------------

    def clear(self) -> None:
        """Fill screen with background colour."""
        self.screen.fill(COLOUR_BG)

    def draw_card(self, card: Card, radius: int = 12) -> None:
        """Draw a rounded card background."""
        pygame.draw.rect(self.screen, COLOUR_CARD, card.rect, border_radius=radius)
        pygame.draw.rect(self.screen, card.colour, card.rect, width=2, border_radius=radius)

    def draw_text(
        self,
        text: str,
        x: int,
        y: int,
        colour: tuple[int, int, int] = COLOUR_TEXT,
        font: str = "medium",
        center: bool = False,
    ) -> pygame.Rect:
        """Render text and return its rect."""
        fonts = {
            "large": self._font_large,
            "medium": self._font_medium,
            "small": self._font_small,
            "title": self._font_title,
        }
        surface = fonts.get(font, self._font_medium).render(text, True, colour)
        rect = surface.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.topleft = (x, y)
        self.screen.blit(surface, rect)
        return rect

    def draw_header(self, subtitle: str = "") -> None:
        """Draw a consistent top header bar."""
        bar = pygame.Rect(0, 0, self.width, self.header_h)
        pygame.draw.rect(self.screen, COLOUR_CARD, bar)
        pygame.draw.line(self.screen, COLOUR_ACCENT, (0, self.header_h), (self.width, self.header_h), 2)
        self.draw_text(self.title, 16, self.header_h // 4, COLOUR_ACCENT, "title")
        if subtitle:
            self.draw_text(subtitle, self.width // 2, self.header_h // 4, COLOUR_MUTED, "small", center=True)

        import datetime

        now = datetime.datetime.now().strftime("%H:%M:%S")
        self.draw_text(now, self.width - int(100 * self.scale), self.header_h // 4, COLOUR_MUTED, "small")

    def draw_sensor_card(
        self,
        rect: pygame.Rect,
        title: str,
        value: str,
        unit: str = "",
        colour: tuple[int, int, int] = COLOUR_ACCENT,
        status: str = "ok",
    ) -> None:
        """Draw a labelled sensor value card."""
        status_colour = {
            "ok": colour,
            "warn": COLOUR_WARNING,
            "error": COLOUR_ERROR,
            "off": COLOUR_MUTED,
        }.get(status, colour)

        pygame.draw.rect(self.screen, COLOUR_CARD, rect, border_radius=10)
        pygame.draw.rect(self.screen, status_colour, rect, width=2, border_radius=10)

        # Title
        self.draw_text(title, rect.x + 10, rect.y + 8, COLOUR_MUTED, "small")
        # Value
        val_surf = self._font_large.render(value, True, status_colour)
        val_rect = val_surf.get_rect(midleft=(rect.x + 12, rect.centery + 6))
        self.screen.blit(val_surf, val_rect)
        # Unit
        if unit:
            unit_surf = self._font_small.render(unit, True, COLOUR_MUTED)
            unit_rect = unit_surf.get_rect(bottomright=(rect.right - 10, rect.bottom - 8))
            self.screen.blit(unit_surf, unit_rect)

    def draw_quit_button(self) -> pygame.Rect:
        """Draw a quit button in the top-right corner, return its rect."""
        size = self.header_h - 8
        btn = pygame.Rect(self.width - size - 4, 4, size, size)
        pygame.draw.rect(self.screen, COLOUR_ERROR, btn, border_radius=8)
        self.draw_text("✕", btn.centerx, btn.centery, COLOUR_WHITE, "medium", center=True)
        return btn

    def draw_progress_bar(
        self,
        x: int,
        y: int,
        w: int,
        h: int,
        value: float,
        max_value: float,
        colour: tuple[int, int, int] = COLOUR_ACCENT,
    ) -> None:
        """Draw a horizontal progress bar."""
        bg_rect = pygame.Rect(x, y, w, h)
        pygame.draw.rect(self.screen, COLOUR_BG, bg_rect, border_radius=4)
        fill = max(0.0, min(1.0, value / max_value)) * w
        if fill > 0:
            fill_rect = pygame.Rect(x, y, int(fill), h)
            pygame.draw.rect(self.screen, colour, fill_rect, border_radius=4)

    # ------------------------------------------------------------------
    # Event handling
    # ------------------------------------------------------------------

    def handle_events(self, quit_rect: pygame.Rect | None = None) -> bool:
        """
        Process pygame events.

        Returns False when the user requests to quit, True otherwise.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key in (pygame.K_q, pygame.K_ESCAPE):
                return False
            if (
                event.type == pygame.MOUSEBUTTONUP
                and quit_rect is not None
                and quit_rect.collidepoint(event.pos)
            ):
                return False
            if event.type == pygame.FINGERUP and quit_rect is not None:
                tx = int(event.x * self.width)
                ty = int(event.y * self.height)
                if quit_rect.collidepoint(tx, ty):
                    return False
        return True

    def flip(self, fps: int = 10) -> None:
        """Update the display and cap frame rate."""
        pygame.display.flip()
        self.clock.tick(fps)

    def close(self) -> None:
        """Tear down pygame."""
        pygame.quit()

    # ------------------------------------------------------------------
    # Context manager
    # ------------------------------------------------------------------

    def __enter__(self) -> SensorDisplay:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


def fatal_error(message: str) -> None:
    """Show a full-screen error message and wait for a keypress."""
    display = SensorDisplay("Error", fullscreen=True)
    display.clear()
    cy = display.height // 2
    display.draw_text("ERROR", display.width // 2, cy - int(60 * display.scale), COLOUR_ERROR, "large", center=True)
    display.draw_text(message, display.width // 2, cy, COLOUR_TEXT, "medium", center=True)
    display.draw_text(
        "Press Q or ESC to exit", display.width // 2, cy + int(60 * display.scale), COLOUR_MUTED, "small", center=True
    )
    display.flip()
    running = True
    while running:
        running = display.handle_events()
    display.close()
    sys.exit(1)
