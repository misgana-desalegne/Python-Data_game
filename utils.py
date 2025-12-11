import math
from heapq import heappush, heappop

# Pathfinding helpers

def neighbors(node):
    x, y = node
    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)):
        yield x+dx, y+dy

def heuristic(a, b):
    (x1,y1),(x2,y2) = a,b
    return abs(x1-x2) + abs(y1-y2)

def astar(start, goal, passable, cols, rows):
    openq = []
    heappush(openq, (0, start))
    came_from = {start: None}
    gscore = {start: 0}
    while openq:
        _, current = heappop(openq)
        if current == goal:
            path = []
            while current:
                path.append(current)
                current = came_from[current]
            path.reverse()
            return path
        for nb in neighbors(current):
            x,y = nb
            if x < 0 or y < 0 or x >= cols or y >= rows:
                continue
            if not passable(x,y) and nb != goal:
                continue
            tentative = gscore[current] + 1
            if nb not in gscore or tentative < gscore[nb]:
                gscore[nb] = tentative
                priority = tentative + heuristic(nb, goal)
                heappush(openq, (priority, nb))
                came_from[nb] = current
    return None

# Tile helpers
def tile_center(tx, ty, tile_size):
    return (tx * tile_size + tile_size//2, ty * tile_size + tile_size//2)

# Deterministic per-tile pseudo-random helper to avoid visual flicker
def tile_random_bool(x, y, chance):
    if chance <= 0:
        return False
    if chance >= 1:
        return True
    v = ((x * 73856093) ^ (y * 19349663)) & 0x7fffffff
    return (v % 10000) < int(chance * 10000)

# Convert screen coords to world coords
import pygame

def screen_to_world(screen_pos, camera):
    sx, sy = screen_pos
    return pygame.math.Vector2(sx + camera.offset.x, sy + camera.offset.y)

def world_to_tile(pos, tile_size):
    x,y = pos
    return int(x)//tile_size, int(y)//tile_size
