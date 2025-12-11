import random
import math
import pygame
from constants import (
    PLAYER_SPEED, ENEMY_SPEED, COLS, ROWS, TILE, MAP_W, MAP_H,
    PROJECTILE_SPEED, PROJECTILE_SIZE, SHOOTING_COOLDOWN, MAGIE_COOLDOWN,
    SPAWN_START_INTERVAL, SPAWN_COUNT_START
)
from utils import tile_center, astar
import utils
import sprites
import world
import state

class Camera:
    def __init__(self, target):
        self.target = target
        self.offset = pygame.math.Vector2(0, 0)
        self.half_w = 500
        self.half_h = 320

    def update(self):
        target_x = self.target.pos.x - self.half_w
        target_y = self.target.pos.y - self.half_h
        target_x = max(0, min(target_x, MAP_W - 500))
        target_y = max(0, min(target_y, MAP_H - 320))
        self.offset.x = target_x
        self.offset.y = target_y

    def apply(self, world_pos):
        return (int(world_pos.x - self.offset.x), int(world_pos.y - self.offset.y))

# Character classes
class Personnage:
    def __init__(self, nom='', vie=100, force=100, endurance=100, rapidite=100, intelligence=100):
        self.nom = nom
        self.vie = vie
        self.max_vie = vie
        self.force = force
        self.endurance = endurance
        self.rapidity = rapidite
        self.intelligence = intelligence
        self.race = "Inconnu"

    def magie(self):
        heal = int(self.intelligence * 0.3)
        self.vie += heal
        if self.vie > self.max_vie:
            self.vie = self.max_vie
        return heal

class MagicienHumain(Personnage):
    def __init__(self, nom='Player'):
        super().__init__(nom, vie=120, force=40, endurance=80, rapidite=90, intelligence=120)
        self.race = "Humain"

class MagicienHobit(Personnage):
    def __init__(self, nom='Hobbit'):
        super().__init__(nom, vie=75, force=25, endurance=60, rapidite=120, intelligence=70)
        self.race = "Hobbit"

class MagicienElfe(Personnage):
    def __init__(self, nom='Elfe'):
        super().__init__(nom, vie=90, force=35, endurance=70, rapidite=120, intelligence=130)
        self.race = "Elfe"

class MagicienNain(Personnage):
    def __init__(self, nom='Nain'):
        super().__init__(nom, vie=150, force=50, endurance=150, rapidite=60, intelligence=60)
        self.race = "Nain"

class MagicienOrque(Personnage):
    def __init__(self, nom='Orque'):
        super().__init__(nom, vie=180, force=70, endurance=160, rapidite=70, intelligence=40)
        self.race = "Orque"

class Projectile:
    def __init__(self, start_pos, direction, damage, owner):
        self.pos = pygame.math.Vector2(start_pos)
        # Use owner's shot speed if available (agent can tune), otherwise global constant
        speed = getattr(owner, 'shot_speed', PROJECTILE_SPEED)
        self.v = direction.normalize() * speed
        self.damage = damage
        self.owner = owner
        self.size = PROJECTILE_SIZE
        self.active = True

    def update(self, dt):
        if not self.active:
            return
        self.pos += self.v * dt
        if not (0 < self.pos.x < MAP_W and 0 < self.pos.y < MAP_H):
            self.active = False

    def draw(self, surf, camera):
        if not self.active:
            return
        screen_pos = camera.apply(self.pos)
        pygame.draw.circle(surf, (180,255,255), screen_pos, self.size)
        pygame.draw.circle(surf, (255,255,255), screen_pos, self.size-2)

class Entity:
    def __init__(self, personnage, x, y, speed=PLAYER_SPEED):
        self.character = personnage
        self.pos = pygame.math.Vector2(x, y)
        self.speed = speed
        self.v = pygame.math.Vector2(0,0)
        self.walk_phase = 0.0
        self.facing_angle = 0.0
        self.size = (32,48)
        self.last_attack = -999
        self.last_magie = -999
        self.path = []
        self.path_index = 0
        self.path_line_alpha = 180
        palette = {
            "Humain": (70,130,220),
            "Hobbit": (200,150,80),
            "Elfe": (100,220,150),
            "Nain": (200,200,170),
            "Orque": (180,90,90),
        }
        self.color = palette.get(self.character.race, (150,150,150))

    def set_path(self, tile_path):
        if not tile_path:
            self.path = []
            self.path_index = 0
            return
        self.path = [pygame.math.Vector2(tile_center(tx,ty, TILE)) for tx,ty in tile_path]
        self.path_index = 0

    def clear_path(self):
        self.path = []
        self.path_index = 0

    def update(self, dt, manual_control=False):
        speed = self.speed
        moved = False

        if manual_control and self.v.length_squared() > 0.0001:
            direction = self.v.normalize()
            self.pos += direction * speed * dt
            if self != state.player:
                self.facing_angle = math.degrees(math.atan2(-direction.y, direction.x))
            moved = True
        elif self.path and self.path_index < len(self.path):
            target = self.path[self.path_index]
            dirvec = target - self.pos
            dist = dirvec.length()
            if dist < 6:
                self.path_index += 1
            else:
                dirnorm = dirvec.normalize()
                self.pos += dirnorm * speed * dt
                self.facing_angle = math.degrees(math.atan2(-dirnorm.y, dirnorm.x))
                moved = True
        else:
            moved = False

        # Clamp to world
        self.pos.x = max(0, min(self.pos.x, MAP_W - 1))
        self.pos.y = max(0, min(self.pos.y, MAP_H - 1))

        if moved:
            self.walk_phase += dt * (self.speed / 120.0)
            self.walk_phase %= 1.0
        else:
            self.walk_phase *= max(0.0, 1.0 - dt*6.0)

    def draw(self, surf, camera):
        screen_pos = camera.apply(self.pos)
        if self.path and self.path_index < len(self.path):
            path_points = [self.pos] + self.path[self.path_index:]
            screen_points = [camera.apply(p) for p in path_points]
            if len(screen_points) >= 2:
                path_surf = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
                path_surf.fill((0,0,0,0))
                pygame.draw.lines(path_surf, (255,255,255,self.path_line_alpha), False, screen_points, 3)
                surf.blit(path_surf, (0,0))
        sprite = sprites.render_character_to_surface(self.color, self.walk_phase, self.facing_angle, self.size)
        r = sprite.get_rect(center=screen_pos)
        surf.blit(sprite, r)
        w = 36
        h = 5
        x = screen_pos[0] - w//2
        y = screen_pos[1] - self.size[1]//2 - 12
        pygame.draw.rect(surf, (120,0,0), (x,y,w,h), border_radius=2)
        ratio = max(0, self.character.vie) / self.character.max_vie
        pygame.draw.rect(surf, (0,200,0), (x,y,int(w*ratio),h), border_radius=2)
        pygame.draw.rect(surf, (20,20,20), (x,y,w,h), 1, border_radius=2)

    def try_shoot(self, now, target_pos=None):
        if now - self.last_attack < SHOOTING_COOLDOWN:
            return None
        if target_pos:
            direction = pygame.math.Vector2(target_pos) - self.pos
        else:
            angle_rad = math.radians(self.facing_angle)
            direction = pygame.math.Vector2(math.cos(angle_rad), -math.sin(angle_rad))
        if direction.length_squared() < 0.0001:
            return None
        direction = direction.normalize()
        self.facing_angle = math.degrees(math.atan2(-direction.y, direction.x))
        damage = int((self.character.intelligence / 100.0) * 25)
        start_pos = self.pos + direction * 15
        projectile = Projectile(start_pos, direction, damage, self)
        self.last_attack = now
        return projectile

    def try_magie(self, now):
        if now - self.last_magie < MAGIE_COOLDOWN:
            return 0
        healed = self.character.magie()
        self.last_magie = now
        return healed

# Spawn and AI

def spawn_player_at_tile(tx, ty):
    px, py = utils.tile_center(tx, ty, TILE)
    p = MagicienHumain(nom="Player")
    state.player = Entity(p, px, py, speed=PLAYER_SPEED)
    state.player.last_attack = -999
    state.all_entities.append(state.player)
    # init camera in state
    state.camera = Camera(state.player)
    return state.player


def spawn_enemy_of_type(race, tx, ty):
    px, py = utils.tile_center(tx, ty, TILE)
    cls_map = {"Hobbit": MagicienHobit, "Elfe": MagicienElfe, "Nain": MagicienNain, "Orque": MagicienOrque}
    cls = cls_map.get(race, MagicienHobit)
    speed_multiplier = 1.0
    if race == "Hobbit": speed_multiplier = 1.15
    elif race == "Nain": speed_multiplier = 0.85
    elif race == "Orque": speed_multiplier = 0.9
    ent = Entity(cls(nom=race), px+random.uniform(-8,8), py+random.uniform(-8,8), speed=ENEMY_SPEED * speed_multiplier)
    state.enemies.append(ent)
    state.all_entities.append(ent)
    return ent


def initial_spawn():
    state.all_entities = []
    state.enemies = []
    state.projectiles = []
    state.score = 0
    state.kills = 0
    state.start_ticks = pygame.time.get_ticks()
    state.game_state = "PLAYING"
    state.current_spawn_interval =  SPAWN_START_INTERVAL
    state.enemies_to_spawn = SPAWN_COUNT_START
    state.last_spawn_time = state.start_ticks / 1000.0
    cx, cy = COLS//2, ROWS//2
    for r in range(0, max(COLS, ROWS)):
        for dx in range(-r, r+1):
            for dy in range(-r, r+1):
                tx, ty = cx+dx, cy+dy
                if 0<=tx<COLS and 0<=ty<ROWS and world.is_passable_tile(tx,ty):
                    spawn_player_at_tile(tx, ty)
                    return


def spawn_wave(num_enemies):
    races = ["Hobbit","Elfe","Nain","Orque"]
    spawn_count = 0
    for _ in range(num_enemies * 4):
        min_dist = 500 + 100
        if random.random() < 0.5:
            tx = random.choice([0, COLS-1])
            ty = random.randint(0, ROWS-1)
        else:
            tx = random.randint(0, COLS-1)
            ty = random.choice([0, ROWS-1])
        if world.is_passable_tile(tx,ty):
            px,py = utils.tile_center(tx,ty,TILE)
            if state.player and math.hypot(px-state.player.pos.x, py-state.player.pos.y) > min_dist:
                spawn_enemy_of_type(random.choice(races), tx, ty)
                spawn_count += 1
                if spawn_count >= num_enemies:
                    break


def enemy_behavior(ent, dt, now):
    target = state.player
    if target and target.character.vie > 0:
        dist_to_player = ent.pos.distance_to(target.pos)
        if dist_to_player <= 200:
            ent.v = pygame.math.Vector2(0,0)
            ent.clear_path()
            if now - ent.last_attack >= SHOOTING_COOLDOWN * 2.5:
                projectile = ent.try_shoot(now, target_pos=target.pos)
                if projectile:
                    state.projectiles.append(projectile)
        elif random.random() < 0.003 or not ent.path:
            if random.random() < 0.6:
                pt = (int(state.player.pos.x)//TILE, int(state.player.pos.y)//TILE)
                sx = int(ent.pos.x)//TILE
                sy = int(ent.pos.y)//TILE
                path = astar((sx,sy), pt, world.is_passable_tile, COLS, ROWS)
                if path:
                    ent.set_path(path)
            else:
                tx = random.randint(1, COLS-2)
                ty = random.randint(1, ROWS-2)
                if world.is_passable_tile(tx,ty):
                    sx = int(ent.pos.x)//TILE
                    sy = int(ent.pos.y)//TILE
                    path = astar((sx,sy), (tx,ty), world.is_passable_tile, COLS, ROWS)
                    if path:
                        ent.set_path(path)
    else:
        if random.random() < 0.005 and not ent.path:
            tx = random.randint(1, COLS-2)
            ty = random.randint(1, ROWS-2)
            if world.is_passable_tile(tx,ty):
                sx = int(ent.pos.x)//TILE
                sy = int(ent.pos.y)//TILE
                path = astar((sx,sy), (tx,ty), world.is_passable_tile, COLS, ROWS)
                if path:
                    ent.set_path(path)
