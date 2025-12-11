# Shared mutable game state
player = None
enemies = []
projectiles = []
all_entities = []
game_state = "PLAYING"
camera = None

score = 0
kills = 0
start_ticks = 0

current_spawn_interval = None
enemies_to_spawn = None
last_spawn_time = None

# floating texts list: [text, pygame.Vector2(pos), ttl, color]
floating_texts = []

running = False
manual_movement = False
