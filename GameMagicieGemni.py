"""
city_magicien.py - Camera Scrolling, Direction Sync, and Advanced Structure
A tile-based world with 360-degree shooting aligned with player direction,
smooth camera scrolling that keeps the player centered, and increased difficulty.

Run: python city_magicien.py
Requires: pygame
"""

try:
    import pygame
except Exception:
    print("Error: pygame is not installed. Install it with: pip install pygame")
    sys.exit(1)
import sys
import math
import random
from heapq import heappush, heappop
from collections import deque

# -------------------
# CONFIG
# -------------------
WIDTH, HEIGHT = 1000, 640
TILE = 40
COLS = 50                     # Increased map size for better scrolling feel
ROWS = 40
MAP_W = COLS * TILE
MAP_H = ROWS * TILE
FPS = 60

PLAYER_SPEED = 180.0          # Increased base speed
ENEMY_SPEED = 100.0           # Increased base enemy speed
SHOOTING_COOLDOWN = 0.25      # Slightly faster attack
MAGIE_COOLDOWN = 4.0
PROJECTILE_SPEED = 600.0
PROJECTILE_SIZE = 6

# Enemy Spawning Difficulty Parameters (More frequent and challenging)
SPAWN_START_INTERVAL = 8.0
SPAWN_INTERVAL_MIN = 2.0
SPAWN_RATE_DECAY = 0.93
SPAWN_COUNT_START = 2
SPAWN_COUNT_INCREMENT = 1

# Colors (Unchanged)
SKY = (135, 206, 245)
ROAD = (56, 56, 60)
SIDEWALK = (180, 180, 170)
BUILDING = (160, 140, 120)
WINDOW_ON = (255, 235, 160)
WINDOW_OFF = (40, 40, 40)
TREE_TRUNK = (80, 50, 20)
TREE_LEAVES = (24, 120, 30)
LAMP = (220, 220, 160)
HUD_BG = (20, 20, 20, 180)
BUTTON_COLOR = (100, 180, 255)
BUTTON_HOVER = (150, 200, 255)
BUTTON_TEXT = (20, 30, 40)
MAGIE_COLOR = (60, 200, 80)
ATTACK_COLOR = (200, 60, 60)
HEALTH_COLOR = (0, 200, 0)
DAMAGED_COLOR = (120, 0, 0)
PROJECTILE_COLOR = (180, 255, 255)

# -------------------
# CAMERA CLASS
# -------------------
class Camera:
    def __init__(self, target):
        self.target = target
        # camera_offset is the world position (top-left) corresponding to screen (0,0)
        self.offset = pygame.math.Vector2(0, 0)
        """
        Launcher for the split project.
        Run this file to start the game (keeps backward compatibility with the original project layout).
        """

        import os
        from game import Game


        if __name__ == "__main__":
            g = Game()
            # Enable RL agent when environment variable USE_AGENT is set to '1'
            if os.environ.get('USE_AGENT', '0') == '1':
                g.agent_control = True
            g.run()