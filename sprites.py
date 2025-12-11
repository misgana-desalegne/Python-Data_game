import math
import pygame

def render_character_to_surface(color, walk_phase, facing_angle, size=(32,48)):
    w,h = size
    surf = pygame.Surface((w,h), pygame.SRCALPHA)
    cx = w//2

    head_color = (230, 210, 190)
    head_points = [
        (cx - 8, 4), (cx + 8, 4),
        (cx + 10, 18), (cx - 10, 18)
    ]
    pygame.draw.polygon(surf, head_color, head_points)

    body_points = [
        (cx - 10, 18), (cx + 10, 18),
        (cx + 8, 42), (cx - 8, 42)
    ]
    pygame.draw.polygon(surf, color, body_points)

    arm_swing = math.sin(walk_phase * 2 * math.pi) * 8
    arm_color = (100, 60, 40)
    arm1_start = (cx - 8, 26)
    arm1_end = (cx - 16, 26 + arm_swing)
    pygame.draw.line(surf, arm_color, arm1_start, arm1_end, 5)
    arm2_start = (cx + 8, 26)
    arm2_end = (cx + 16, 26 - arm_swing)
    pygame.draw.line(surf, arm_color, arm2_start, arm2_end, 5)

    leg_swing = math.sin(walk_phase * 2 * math.pi) * 8
    leg_color = (40, 40, 40)
    leg1_start = (cx - 4, 42)
    leg1_end = (cx - 4 - leg_swing, 48)
    pygame.draw.line(surf, leg_color, leg1_start, leg1_end, 5)
    leg2_start = (cx + 4, 42)
    leg2_end = (cx + 4 + leg_swing, 48)
    pygame.draw.line(surf, leg_color, leg2_start, leg2_end, 5)

    pygame.draw.circle(surf, (40, 40, 40), (cx - 4, 10), 2)
    pygame.draw.circle(surf, (40, 40, 40), (cx + 4, 10), 2)

    rotated = pygame.transform.rotate(surf, -facing_angle)
    return rotated
