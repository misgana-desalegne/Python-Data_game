import random
import math
import pickle

# Simple tabular Q-learning agent with discretized state for the PyGame environment.
# State features: distance bucket to nearest enemy, angle bucket to nearest enemy, shoot_cooldown_ready (0/1)
# Actions: combinations of 8-direction movement + stay, and shoot on/off => 9*2 = 18 actions

DISTANCE_BUCKETS = [50, 120, 240, 480]  # thresholds
ANGLE_BUCKETS = 8

class RLAgent:
    def __init__(self, alpha=0.5, gamma=0.99, epsilon=1.0, min_epsilon=0.05, epsilon_decay=0.995):
        self.alpha = alpha
        self.gamma = gamma
        self.epsilon = epsilon
        self.min_epsilon = min_epsilon
        self.epsilon_decay = epsilon_decay
        self.q = {}  # mapping state -> [action_values]
        self.actions = self._build_actions()
        self.last_state = None
        self.last_action = None

    def _build_actions(self):
        # Directions (9) x Shoot (2) x speed choices (3) x shot speed choices (3)
        dirs = [
            (0,0),(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)
        ]
        speed_choices = [0.8, 1.0, 1.2]
        shot_speed_choices = [0.8, 1.0, 1.3]
        actions = []
        for dx,dy in dirs:
            for shoot in (0,1):
                for s_idx in range(len(speed_choices)):
                    for ss_idx in range(len(shot_speed_choices)):
                        actions.append((dx,dy,shoot,s_idx,ss_idx))
        self.speed_choices = speed_choices
        self.shot_speed_choices = shot_speed_choices
        return actions

    def _discretize(self, state):
        # state is the module `state` imported from the game; we expect attributes: player, enemies, and current time
        player = state.player
        enemies = state.enemies
        if not player or not enemies:
            # no enemy -> far distance, angle 0, no cooldown
            return (len(DISTANCE_BUCKETS), 0, 1)
        # find nearest enemy
        px, py = player.pos.x, player.pos.y
        nearest = None
        nd = float('inf')
        for e in enemies:
            d = math.hypot(e.pos.x - px, e.pos.y - py)
            if d < nd:
                nd = d
                nearest = e
        # distance bucket
        db = 0
        for i,thr in enumerate(DISTANCE_BUCKETS):
            if nd <= thr:
                db = i
                break
        else:
            db = len(DISTANCE_BUCKETS)
        # angle bucket
        if nearest:
            dx = nearest.pos.x - px
            dy = nearest.pos.y - py
            ang = math.degrees(math.atan2(-dy, dx)) % 360
            ang_bucket = int(ang / (360.0 / ANGLE_BUCKETS))
        else:
            ang_bucket = 0
        # cooldown ready
        shoot_ready = 1 if (state and (state.player and (state and hasattr(state.player,'last_attack') and (state and hasattr(state,'start_ticks')))) ) else 1
        # The above expression avoids relying on external time; caller may set cooldown as needed.
        return (db, ang_bucket, shoot_ready)

    def _ensure_state(self, s):
        if s not in self.q:
            self.q[s] = [0.0 for _ in range(len(self.actions))]

    def act(self, env_state):
        s = self._discretize(env_state)
        self._ensure_state(s)
        if random.random() < self.epsilon:
            a = random.randrange(len(self.actions))
        else:
            vals = self.q[s]
            maxv = max(vals)
            # break ties randomly
            candidates = [i for i,v in enumerate(vals) if v == maxv]
            a = random.choice(candidates)
        self.last_state = s
        self.last_action = a
        return a

    def update(self, reward, next_env_state, done=False):
        if self.last_state is None or self.last_action is None:
            return
        s = self.last_state
        a = self.last_action
        s2 = self._discretize(next_env_state)
        self._ensure_state(s2)
        qsa = self.q[s][a]
        qsa_next = max(self.q[s2]) if not done else 0.0
        self.q[s][a] = qsa + self.alpha * (reward + self.gamma * qsa_next - qsa)
        if done:
            # episode end -> decay epsilon
            self.epsilon = max(self.min_epsilon, self.epsilon * self.epsilon_decay)
        self.last_state = None
        self.last_action = None

    def save(self, path):
        with open(path, 'wb') as f:
            pickle.dump({'q': self.q, 'epsilon': self.epsilon}, f)

    def load(self, path):
        with open(path, 'rb') as f:
            data = pickle.load(f)
            self.q = data.get('q', {})
            self.epsilon = data.get('epsilon', self.epsilon)

    # helper to decode action index into movement vector and shoot flag
    def decode_action(self, idx):
        return self.actions[idx]


KILL_REWARD = 10.0
DEATH_PENALTY = -20.0
STEP_PENALTY = -0.01
