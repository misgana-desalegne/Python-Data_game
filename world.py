import random
import pygame
from constants import COLS, ROWS, TILE, SKY, ROAD, SIDEWALK, BUILDING, WINDOW_ON, WINDOW_OFF, TREE_TRUNK, TREE_LEAVES, LAMP
from utils import tile_center, tile_random_bool


def generate_city(seed=None):
    if seed is not None:
        random.seed(seed)
    grid = [['empty' for _ in range(ROWS)] for _ in range(COLS)]

    major_h_roads = [r for r in range(2, ROWS-2, 6)]
    major_v_roads = [c for c in range(2, COLS-2, 7)]

    for r in major_h_roads:
        for c in range(COLS):
            grid[c][r] = 'road_h'
            if r+1 < ROWS: grid[c][r+1] = 'road_h'
    for c in major_v_roads:
        for r in range(ROWS):
            grid[c][r] = 'road_v'
            if c+1 < COLS: grid[c+1][r] = 'road_v'

    for c in range(COLS):
        for r in range(ROWS):
            if grid[c][r].startswith('road'):
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx,ny = c+dx, r+dy
                    if 0 <= nx < COLS and 0 <= ny < ROWS and grid[nx][ny] == 'empty':
                        grid[nx][ny] = 'sidewalk'

    for c in range(COLS):
        for r in range(ROWS):
            if grid[c][r] == 'empty':
                if random.random() < 0.78:
                    grid[c][r] = 'building'
                else:
                    grid[c][r] = 'park'

    for _ in range(6):
        cx = random.randint(4, COLS-6)
        cy = random.randint(4, ROWS-6)
        for dx in range(-2,3):
            for dy in range(-2,3):
                x,y = cx+dx, cy+dy
                if 0 <= x < COLS and 0 <= y < ROWS:
                    grid[x][y] = 'plaza'

    return grid

CITY = generate_city(seed=42)


def is_passable_tile(x, y):
    if x < 0 or x >= COLS or y < 0 or y >= ROWS:
        return False
    t = CITY[x][y]
    return t in ('road_h','road_v','sidewalk','park','plaza')


def draw_city(surface, camera):
    surface.fill(SKY)
    start_col = max(0, int(camera.offset.x // TILE) - 1)
    end_col = min(COLS, int((camera.offset.x + surface.get_width()) // TILE) + 2)
    start_row = max(0, int(camera.offset.y // TILE) - 1)
    end_row = min(ROWS, int((camera.offset.y + surface.get_height()) // TILE) + 2)

    for x in range(start_col, end_col):
        for y in range(start_row, end_row):
            t = CITY[x][y]
            world_pos = pygame.math.Vector2(x * TILE, y * TILE)
            rx, ry = camera.apply(world_pos)

            if t.startswith('road'):
                pygame.draw.rect(surface, ROAD, (rx, ry, TILE, TILE))
                if t == 'road_h':
                    cx, cy = rx + TILE//2, ry + TILE//2
                    pygame.draw.line(surface, (220,220,220), (rx+6, cy), (rx+TILE-6, cy), 2)
                else:
                    cx, cy = rx + TILE//2, ry + TILE//2
                    pygame.draw.line(surface, (220,220,220), (cx, ry+6), (cx, ry+TILE-6), 2)
            elif t == 'sidewalk':
                pygame.draw.rect(surface, SIDEWALK, (rx, ry, TILE, TILE))
                pygame.draw.rect(surface, (200,200,200), (rx+4, ry+4, TILE-8, TILE-8), 1)
            elif t == 'building':
                pygame.draw.rect(surface, BUILDING, (rx, ry, TILE, TILE))
                pygame.draw.polygon(surface, (140, 120, 100), [(rx, ry+TILE), (rx+TILE, ry+TILE), (rx+TILE, ry)])
                pygame.draw.rect(surface, BUILDING, (rx+2, ry+2, TILE-4, TILE-4))
                for wx in range(2):
                    for wy in range(2):
                        wxp = rx + 6 + wx * (TILE//2)
                        wyp = ry + 6 + wy * (TILE//2)
                        w_size = (TILE//2)-10
                        if ((x*31 + y*17 + wx*7 + wy*11) % 2) == 1:
                            pygame.draw.rect(surface, WINDOW_ON, (wxp, wyp, w_size, w_size))
                        else:
                            pygame.draw.rect(surface, WINDOW_OFF, (wxp, wyp, w_size, w_size))
            elif t == 'park':
                pygame.draw.rect(surface, (80,150,90), (rx, ry, TILE, TILE))
                if tile_random_bool(x, y, 0.20):
                    cx = rx + TILE//2
                    cy = ry + TILE//2
                    pygame.draw.rect(surface, TREE_TRUNK, (cx-3, cy+4, 6, 10))
                    leaf_points = [(cx, cy-10), (cx-10, cy+5), (cx+10, cy+5)]
                    pygame.draw.polygon(surface, TREE_LEAVES, leaf_points)
            elif t == 'plaza':
                pygame.draw.rect(surface, (220, 200, 170), (rx, ry, TILE, TILE))
                pygame.draw.circle(surface, (200,180,150), (rx+TILE//2, ry+TILE//2), 6)

    for x in range(start_col, end_col):
        for y in range(start_row, end_row):
            if CITY[x][y] == 'sidewalk':
                adj_to_road = False
                for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
                    nx,ny = x+dx, y+dy
                    if 0<=nx<COLS and 0<=ny<ROWS and CITY[nx][ny].startswith('road'):
                        adj_to_road = True
                if adj_to_road and tile_random_bool(x, y, 0.04):
                    world_pos = pygame.math.Vector2(x * TILE, y * TILE)
                    rx, ry = camera.apply(world_pos)
                    pygame.draw.rect(surface, LAMP, (rx + TILE//2 - 2, ry + 4, 4, 20))
                    pygame.draw.circle(surface, (255, 255, 100), (rx+TILE//2, ry+2), 4)
