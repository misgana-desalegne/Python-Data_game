import pygame
from constants import BUTTON_COLOR, BUTTON_HOVER, BUTTON_TEXT, HUD_BG, MAGIE_COLOR, ATTACK_COLOR
import state

# Fonts will be initialized in game module and injected if needed
font = None
small_font = None
big_font = None

class Button:
    def __init__(self, rect, text, action, label_font=None):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action
        self.color = BUTTON_COLOR
        self.hover_color = BUTTON_HOVER
        self.current_color = self.color
        self.label_font = label_font or pygame.font.SysFont("Arial", 24)
        self.label = self.label_font.render(text, True, BUTTON_TEXT)
        self.label_rect = self.label.get_rect(center=self.rect.center)

    def draw(self, surf):
        pygame.draw.rect(surf, self.current_color, self.rect, border_radius=8)
        surf.blit(self.label, self.label_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            if self.rect.collidepoint(event.pos):
                self.current_color = self.hover_color
            else:
                self.current_color = self.color
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                return self.action
        return None


def draw_text(surf, text, size, x, y, color=(240,240,240), fnt=None):
    f = fnt or pygame.font.SysFont("Arial", size)
    surf.blit(f.render(text, True, color), (x,y))

# Floating texts

def spawn_floating(text, pos, color=(255,255,255), ttl=1.0):
    state.floating_texts.append([text, pygame.math.Vector2(pos), ttl, color])

def update_draw_floating(surf, dt, camera):
    for i in range(len(state.floating_texts)-1, -1, -1):
        txt, pos, t, color = state.floating_texts[i]
        screen_pos = camera.apply(pos)
        label = small_font.render(str(txt), True, color)
        surf.blit(label, screen_pos)
        pos.y -= dt * 30
        state.floating_texts[i][2] -= dt
        if state.floating_texts[i][2] <= 0:
            state.floating_texts.pop(i)

# Game over and HUD
buttons = []

def draw_game_over(surf, score, kills, elapsed):
    global buttons
    overlay = pygame.Surface((surf.get_width(), surf.get_height()), pygame.SRCALPHA)
    overlay.fill((0,0,0,180))
    surf.blit(overlay, (0,0))
    text = big_font.render("YOU DIED", True, (255,100,100))
    surf.blit(text, (surf.get_width()//2 - text.get_width()//2, surf.get_height()//2 - 100))
    score_text = font.render(f"Final Score: {score} | Kills: {kills} | Time: {int(elapsed)}s", True, (230,230,230))
    surf.blit(score_text, (surf.get_width()//2 - score_text.get_width()//2, surf.get_height()//2 - 50))
    restart_rect = (surf.get_width()//2 - 160, surf.get_height()//2 + 20, 150, 50)
    quit_rect = (surf.get_width()//2 + 10, surf.get_height()//2 + 20, 150, 50)
    if not buttons or state.game_state != "GAMEOVER_DRAWN":
        buttons = [
            Button(restart_rect, "Restart (R)", "RESTART", label_font=big_font),
            Button(quit_rect, "Quit (Q)", "QUIT", label_font=big_font)
        ]
        state.game_state = "GAMEOVER_DRAWN"
    for button in buttons:
        button.draw(surf)


def handle_game_over_input(event):
    global buttons
    if buttons:
        for button in buttons:
            action = button.handle_event(event)
            if action == "RESTART":
                from entities import initial_spawn
                initial_spawn()
                return True
            elif action == "QUIT":
                state.running = False
                return True
    return False


def draw_hud(surf, player_ent, score, kills, elapsed, now):
    hud_rect = pygame.Surface((340, 100), pygame.SRCALPHA)
    hud_rect.fill(HUD_BG)
    surf.blit(hud_rect, (10,10))
    draw_text(surf, f"Player: {player_ent.character.nom}", 18, 18, 14, fnt=font)
    draw_text(surf, f"Race: {player_ent.character.race}", 14, 18, 36, color=(180,220,255), fnt=small_font)
    w_hp = 180
    h_hp = 12
    x_hp = 140
    y_hp = 18
    pygame.draw.rect(surf, (120,0,0), (x_hp, y_hp, w_hp, h_hp), border_radius=3)
    ratio = max(0, player_ent.character.vie) / player_ent.character.max_vie
    pygame.draw.rect(surf, (0,200,0), (x_hp, y_hp, int(w_hp*ratio), h_hp), border_radius=3)
    draw_text(surf, f"{player_ent.character.vie}/{player_ent.character.max_vie}", 12, x_hp + w_hp + 5, y_hp, fnt=small_font)
    draw_text(surf, f"Force: {player_ent.character.force} | Endurance: {player_ent.character.endurance}", 14, 18, 55, fnt=small_font)
    draw_text(surf, f"Rapidité: {player_ent.character.rapidity} | Intel: {player_ent.character.intelligence}", 14, 18, 75, fnt=small_font)
    score_rect = pygame.Surface((240, 100), pygame.SRCALPHA)
    score_rect.fill(HUD_BG)
    surf.blit(score_rect, (surf.get_width() - 250, 10))
    draw_text(surf, f"Score: {score}", 20, surf.get_width() - 240, 16, color=(255,255,100), fnt=font)
    draw_text(surf, f"Kills: {kills}", 16, surf.get_width() - 240, 42, fnt=font)
    draw_text(surf, f"Time: {int(elapsed)}s", 16, surf.get_width() - 120, 42, fnt=font)
    time_to_next = max(0, int(state.current_spawn_interval - (now - state.last_spawn_time)))
    draw_text(surf, f"Next Wave in: {time_to_next}s", 14, surf.get_width() - 240, 68, color=(255,180,100), fnt=small_font)
    draw_text(surf, f"Enemies: {state.enemies_to_spawn}", 14, surf.get_width() - 240, 85, color=(255,180,100), fnt=small_font)
    atk_ready = min(1.0, (now - player_ent.last_attack) / 0.25) if 0.25>0 else 1.0
    mag_ready = min(1.0, (now - player_ent.last_magie) / 4.0) if 4.0>0 else 1.0
    bar_width = 180
    bar_height = 10
    y_shoot = surf.get_height() - 40
    x_shoot = 120
    pygame.draw.rect(surf, (40,40,40), (x_shoot, y_shoot, bar_width, bar_height))
    pygame.draw.rect(surf, ATTACK_COLOR, (x_shoot, y_shoot, int(bar_width*atk_ready), bar_height))
    draw_text(surf, "Shoot (SPACE)", 12, 18, y_shoot - 2, fnt=small_font)
    y_magie = surf.get_height() - 20
    pygame.draw.rect(surf, (40,40,40), (x_shoot, y_magie, bar_width, bar_height))
    pygame.draw.rect(surf, MAGIE_COLOR, (x_shoot, y_magie, int(bar_width*mag_ready), bar_height))
    draw_text(surf, "Magie (M)", 12, 18, y_magie - 2, fnt=small_font)
    draw_text(surf, "Left-click to pathfind. WASD for 8-way manual move. Face direction aligns with mouse.", 14, surf.get_width()//2 - 250, surf.get_height() - 20, fnt=small_font)
