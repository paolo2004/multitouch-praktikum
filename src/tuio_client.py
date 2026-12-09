"""Praktikum 4: eigener TUIO-Client mit pygame.

Empfängt die Cursor des Trackers (Praktikum 3) auf Port 3333 und zeichnet sie.
"""
import queue
import threading

import pygame
from pythontuio import TuioClient, TuioListener

TUIO_IP = "127.0.0.1"
TUIO_PORT = 3333

WINDOW_WIDTH = 1280
WINDOW_HEIGHT = 720
FPS = 60

BACKGROUND = (30, 30, 30)
TOUCH_COLOR = (0, 200, 255)
TRAIL_COLOR = (90, 90, 220)
TEXT_COLOR = (255, 255, 255)
TOUCH_RADIUS = 20
MAX_TRAIL = 50          # so viele Positionen pro Finger merken


class Listener(TuioListener):
    """Läuft im TUIO-Thread: legt die Events nur in die Queue, ändert sonst nichts."""

    def __init__(self, events):
        self.events = events

    def add_tuio_cursor(self, cur):
        x, y = cur.position
        self.events.put(("down", cur.session_id, x, y))

    def update_tuio_cursor(self, cur):
        x, y = cur.position
        self.events.put(("move", cur.session_id, x, y))

    def remove_tuio_cursor(self, cur):
        self.events.put(("up", cur.session_id, 0.0, 0.0))


def start_tuio(events):
    """TuioClient erstellen und in einem eigenen Thread starten (start() blockiert)."""
    client = TuioClient((TUIO_IP, TUIO_PORT))
    client.add_listener(Listener(events))
    thread = threading.Thread(target=client.start, daemon=True)
    thread.start()
    return client


def to_screen(x, y, width, height):
    """TUIO-Koordinaten (0..1) -> Pixel im aktuellen Fenster."""
    return int(x * width), int(y * height)


def handle_tuio_events(events, touches):
    """
    Holt alle wartenden Events aus der Queue (Haupt-Thread).
    touches: dict {session_id: [(x, y), ...]}, normalisierte Positionen, letzte = aktuell
    """
    while True:
        try:
            kind, sid, x, y = events.get_nowait()
        except queue.Empty:
            return

        if kind == "down":
            touches[sid] = [(x, y)]
            print(f"fingerDown  id={sid}  x={x:.3f}  y={y:.3f}")
        elif kind == "move":
            trail = touches.setdefault(sid, [])
            trail.append((x, y))
            del trail[:-MAX_TRAIL]      # nur die letzten MAX_TRAIL Punkte behalten
        elif kind == "up":
            touches.pop(sid, None)
            print(f"fingerUp    id={sid}")


def draw(screen, font, touches):
    screen.fill(BACKGROUND)
    width, height = screen.get_size()

    for sid, trail in touches.items():
        points = [to_screen(x, y, width, height) for x, y in trail]
        if len(points) >= 2:
            pygame.draw.lines(screen, TRAIL_COLOR, False, points, 2)
        cx, cy = points[-1]
        pygame.draw.circle(screen, TOUCH_COLOR, (cx, cy), TOUCH_RADIUS)
        label = font.render(str(sid), True, TEXT_COLOR)
        screen.blit(label, (cx + TOUCH_RADIUS, cy - TOUCH_RADIUS))

    info = font.render(f"Touches: {len(touches)}", True, TEXT_COLOR)
    screen.blit(info, (10, 10))
    pygame.display.flip() # update the full display Surface to the screen


def main():
    events = queue.Queue()
    start_tuio(events)

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.RESIZABLE)
    pygame.display.set_caption("TUIO-Client")
    font = pygame.font.SysFont(None, 28)
    clock = pygame.time.Clock() # create an object to help track time

    touches = {}
    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        handle_tuio_events(events, touches)
        draw(screen, font, touches)
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
