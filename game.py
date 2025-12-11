import sys
try:
    import pygame
except Exception:
    print("Error: pygame is not installed. Install it with: pip install pygame")
    sys.exit(1)

import math
import time
from constants import WIDTH, HEIGHT, FPS, TILE, SPAWN_START_INTERVAL, SPAWN_INTERVAL_MIN, SPAWN_RATE_DECAY, SPAWN_COUNT_INCREMENT, COLS, ROWS
import state
import world
import entities
import ui
import rl_agent

# Initialize pygame and fonts
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()
pygame.display.set_caption("City Magicien — Camera Scrolling & Advanced")
ui.font = pygame.font.SysFont("Arial", 18)
ui.small_font = pygame.font.SysFont("Arial", 14)
ui.big_font = pygame.font.SysFont("Arial", 36, bold=True)

# Expose fonts for other modules
font = ui.font
small_font = ui.small_font
big_font = ui.big_font

class Game:
    def __init__(self):
        self.manual_movement = False
        self.running = False
        # Agent (disabled by default). Set to True to let RL agent control the player.
        self.agent_control = False
        self.agent = rl_agent.RLAgent()
        # headless flag controls whether to render/draw each frame
        self.headless = False

    def run(self):
        state.start_ticks = pygame.time.get_ticks()
        entities.initial_spawn()
        self.running = True
        state.running = True

        while self.running:
            dt = clock.tick(FPS) / 1000.0
            now = pygame.time.get_ticks() / 1000.0
            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    state.running = False
                elif state.game_state == "PLAYING":
                    if event.type == pygame.MOUSEBUTTONDOWN:
                        if event.button == 1 and state.player:
                            world_click = ui.small_font and None
                            # convert using utils
                            from utils import screen_to_world, world_to_tile
                            world_click = screen_to_world(event.pos, state.camera)
                            tx,ty = world_to_tile(world_click, TILE)
                            if 0<=tx<COLS and 0<=ty<ROWS and world.is_passable_tile(tx,ty):
                                sx,sy = int(state.player.pos.x)//TILE, int(state.player.pos.y)//TILE
                                from utils import astar
                                path = astar((sx,sy), (tx,ty), world.is_passable_tile, COLS, ROWS)
                                if path:
                                    state.player.set_path(path)
                    elif event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_r:
                            entities.initial_spawn()
                        if event.key == pygame.K_q:
                            self.running = False
                            state.running = False

                elif state.game_state.startswith("GAMEOVER"):
                    if ui.handle_game_over_input(event):
                        continue
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_r:
                            entities.initial_spawn()
                        if event.key == pygame.K_q:
                            self.running = False
                            state.running = False

            if state.game_state == "PLAYING" and state.player and state.player.character.vie > 0:
                keys = pygame.key.get_pressed()
                mv = pygame.math.Vector2(0,0)
                if keys[pygame.K_w] or keys[pygame.K_UP]: mv.y = -1
                if keys[pygame.K_s] or keys[pygame.K_DOWN]: mv.y = 1
                if keys[pygame.K_a] or keys[pygame.K_LEFT]: mv.x = -1
                if keys[pygame.K_d] or keys[pygame.K_RIGHT]: mv.x = 1

                if mv.length_squared() > 0:
                    state.player.v = mv
                    self.manual_movement = True
                    state.manual_movement = True
                    state.player.clear_path()
                    # Face the movement direction when using keyboard movement
                    mv_norm = mv.normalize()
                    state.player.facing_angle = math.degrees(math.atan2(-mv_norm.y, mv_norm.x))
                else:
                    state.player.v = pygame.math.Vector2(0,0)
                    self.manual_movement = False
                    state.manual_movement = False

                if keys[pygame.K_SPACE]:
                    from utils import screen_to_world
                    world_mouse = screen_to_world(mouse_pos, state.camera)
                    projectile = state.player.try_shoot(now, target_pos=world_mouse)
                    if projectile:
                        state.projectiles.append(projectile)
                else:
                    # Only align facing to mouse when not moving with keyboard
                    if not self.manual_movement:
                        from utils import screen_to_world
                        world_mouse = screen_to_world(mouse_pos, state.camera)
                        direction = world_mouse - state.player.pos
                        if direction.length_squared() > 0.0001:
                            direction = direction.normalize()
                            state.player.facing_angle = math.degrees(math.atan2(-direction.y, direction.x))

                # If agent control is enabled, override movement/aim/shoot decisions
                if self.agent_control:
                    # Let agent choose an action index
                    aidx = self.agent.act(state)
                    dx,dy,shoot,s_idx,ss_idx = self.agent.decode_action(aidx)
                    # apply movement direction
                    state.player.v = pygame.math.Vector2(dx, dy)
                    if state.player.v.length_squared() > 0.0001:
                        mv_norm = state.player.v.normalize()
                        state.player.facing_angle = math.degrees(math.atan2(-mv_norm.y, mv_norm.x))
                    # apply chosen speed multiplier and shot speed
                    try:
                        sp = self.agent.speed_choices[s_idx]
                        ss = self.agent.shot_speed_choices[ss_idx]
                        state.player.speed = entities.PLAYER_SPEED * sp
                        state.player.shot_speed = entities.PROJECTILE_SPEED * ss
                    except Exception:
                        # fall back to defaults
                        state.player.speed = entities.PLAYER_SPEED
                        state.player.shot_speed = entities.PROJECTILE_SPEED
                    # handle shooting
                    if shoot:
                        proj = state.player.try_shoot(now, target_pos=None)
                        if proj:
                            state.projectiles.append(proj)
                    # small per-step reward (penalty)
                    self.agent.update(rl_agent.STEP_PENALTY, state, done=False)

                if keys[pygame.K_m]:
                    healed = state.player.try_magie(now)
                    if healed:
                        ui.spawn_floating(f"+{healed}", state.player.pos + pygame.math.Vector2(0,-20), ui.MAGIE_COLOR)

                if now - state.last_spawn_time >= state.current_spawn_interval:
                    entities.spawn_wave(state.enemies_to_spawn)
                    state.last_spawn_time = now
                    state.current_spawn_interval = max(SPAWN_INTERVAL_MIN, state.current_spawn_interval * SPAWN_RATE_DECAY)
                    state.enemies_to_spawn += SPAWN_COUNT_INCREMENT
                    ui.spawn_floating(f"Wave! Next in {int(state.current_spawn_interval)}s", state.player.pos + pygame.math.Vector2(0, -HEIGHT/2 + 50), (255, 200, 50), 2.0)

                for e in list(state.enemies):
                    entities.enemy_behavior(e, dt, now)
                    e.update(dt, manual_control=False)

                state.player.update(dt, manual_control=self.manual_movement)
                state.camera.update()

                for p in list(state.projectiles):
                    p.update(dt)
                    if not p.active:
                        try:
                            state.projectiles.remove(p)
                        except ValueError:
                            pass
                        continue
                    targets = state.enemies if p.owner is state.player else [state.player]
                    for t in targets:
                        if t is state.player and not t.character.vie > 0:
                            continue
                        if t.character.vie > 0:
                            dist = p.pos.distance_to(t.pos)
                            if dist < p.size + t.size[0] // 3:
                                t.character.vie -= p.damage
                                ui.spawn_floating(f"-{p.damage}", t.pos + pygame.math.Vector2(0,-16), (200,60,60))
                                p.active = False
                                if t.character.vie <= 0:
                                    t.character.vie = 0
                                    if t is state.player:
                                        state.game_state = "GAMEOVER"
                                        # inform agent of death
                                        if self.agent_control:
                                            self.agent.update(rl_agent.DEATH_PENALTY, state, done=True)
                                        break
                                    else:
                                        state.kills += 1
                                        state.score += 100
                                        ui.spawn_floating("Kill!", t.pos, (255,180,180), 1.5)
                                        try:
                                            state.enemies.remove(t)
                                            state.all_entities.remove(t)
                                        except ValueError:
                                            pass
                                        state.score += 50
                                        # inform agent of kill reward
                                        if self.agent_control:
                                            self.agent.update(rl_agent.KILL_REWARD, state, done=False)
                                break
                    if not p.active and p in state.projectiles:
                        try:
                            state.projectiles.remove(p)
                        except ValueError:
                            pass

                if state.player.character.vie <= 0:
                    state.game_state = "GAMEOVER"

            # Draw (skip drawing when headless)
            if not self.headless:
                world.draw_city(screen, state.camera)
                if state.player:
                    for e in state.enemies:
                        e.draw(screen, state.camera)
                    state.player.draw(screen, state.camera)
                for p in state.projectiles:
                    p.draw(screen, state.camera)
                ui.update_draw_floating(screen, dt, state.camera)
                elapsed = (pygame.time.get_ticks() - state.start_ticks) // 1000
                if state.player:
                    ui.draw_hud(screen, state.player, state.score, state.kills, elapsed, now)
                if state.game_state.startswith("GAMEOVER") and state.player:
                    ui.draw_game_over(screen, state.score, state.kills, elapsed)
                pygame.display.flip()
    def run_steps(self, max_steps=10000):
        """Run the game for up to max_steps frames (headless-friendly). Returns tuple (done, info).
        Done is True when player died (GAMEOVER) or steps exceeded.
        """
        state.start_ticks = pygame.time.get_ticks()
        entities.initial_spawn()
        self.running = True
        state.running = True
        self.headless = True
        steps = 0
        total_reward = 0.0

        while self.running and steps < max_steps:
            # fixed dt for faster training
            dt = 1.0 / 60.0
            now = pygame.time.get_ticks() / 1000.0

            # Process a minimal event queue to keep OS happy
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                    state.running = False

            # Run one frame of logic (reuse code by calling small subset)
            # Update enemies
            for e in list(state.enemies):
                entities.enemy_behavior(e, dt, now)
                e.update(dt, manual_control=False)

            # Player update
            state.player.update(dt, manual_control=self.manual_movement)
            state.camera.update()

            # Projectiles
            for p in list(state.projectiles):
                p.update(dt)
                if not p.active:
                    try:
                        state.projectiles.remove(p)
                    except ValueError:
                        pass
                    continue
                targets = state.enemies if p.owner is state.player else [state.player]
                for t in targets:
                    if t is state.player and not t.character.vie > 0:
                        continue
                    if t.character.vie > 0:
                        dist = p.pos.distance_to(t.pos)
                        if dist < p.size + t.size[0] // 3:
                            t.character.vie -= p.damage
                            p.active = False
                            if t.character.vie <= 0:
                                t.character.vie = 0
                                if t is state.player:
                                    state.game_state = "GAMEOVER"
                                else:
                                    state.kills += 1
                                    state.score += 100
                                    try:
                                        state.enemies.remove(t)
                                        state.all_entities.remove(t)
                                    except ValueError:
                                        pass
                                    state.score += 50
            if state.player.character.vie <= 0:
                state.game_state = "GAMEOVER"

            # Agent step penalty
            if self.agent_control:
                self.agent.update(rl_agent.STEP_PENALTY, state, done=False)

            steps += 1

            if state.game_state == "GAMEOVER":
                break

        done = (state.game_state == "GAMEOVER")
        return done, {"steps": steps, "score": state.score, "kills": state.kills}

        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    Game().run()
