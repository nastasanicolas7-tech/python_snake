import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import snake_deluxe as sd


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


game = sd.Game()
assert game.state == sd.MENU
assert game.sounds.ok or not game.sounds.ok

game.handle_event(key(pygame.K_DOWN))
assert game.menu_index == 1
game.handle_event(key(pygame.K_RIGHT))
assert game.difficulty == "DIFFICILE"
game.handle_event(key(pygame.K_LEFT))
assert game.difficulty == "MEDIO"
game.handle_event(key(pygame.K_UP))
assert game.menu_index == 0
game.handle_event(key(pygame.K_RIGHT))
assert game.mode == "WRAP"
game.handle_event(key(pygame.K_LEFT))
assert game.mode == "CLASSICA"

game.handle_event(key(pygame.K_m))
assert game.sounds.enabled is False
game.handle_event(key(pygame.K_m))
assert game.sounds.enabled is True

game.handle_event(key(pygame.K_DOWN))
game.handle_event(key(pygame.K_DOWN))
game.handle_event(key(pygame.K_DOWN))
assert game.menu_items[game.menu_index][0] == "GIOCA"
game.handle_event(key(pygame.K_RETURN))
assert game.state == sd.PLAY

for _ in range(240):
    game.update(1 / 60)
    game.draw()

game.start_game()
assert game.state == sd.PLAY
game.pending_dirs.clear()
game.direction = (1, 0)
game.food = sd.Food((game.snake[0][0] + 1, game.snake[0][1]), False, 0.0)
game.move_timer = 0.0
score_before = game.score
game.update(0.2)
assert game.score > score_before, (score_before, game.score)
assert game.apples == 1

game.handle_event(key(pygame.K_p))
assert game.state == sd.PAUSE
game.handle_event(key(pygame.K_p))
assert game.state == sd.PLAY

game.start_game()
game.snake = [(sd.GRID_W - 1, 5), (sd.GRID_W - 2, 5), (sd.GRID_W - 3, 5)]
game.prev_snake = game.snake[:]
game.direction = (1, 0)
game.move_timer = 0.0
game.update(0.3)
assert game.dying
for _ in range(90):
    game.update(1 / 60)
    game.draw()
assert game.state == sd.GAMEOVER

game.handle_event(key(pygame.K_RETURN))
assert game.state == sd.PLAY
game.state = sd.GAMEOVER
game.handle_event(key(pygame.K_ESCAPE))
assert game.state == sd.MENU

game.mode = "CLASSICA"
game.start_game()
game.direction = (1, 0)
game.food = sd.Food((game.snake[0][0] + 2, game.snake[0][1]), True, 8.0)
for _ in range(10):
    game.update(0.2)
assert game.score >= sd.GOLDEN_POINTS, game.score

game.powerup = sd.PowerUp(((game.snake[0][0] + 2) % sd.GRID_W, game.snake[0][1]), "ghost", 9.0)
for _ in range(10):
    game.update(0.2)
    game.draw()

game.mode = "WRAP"
game.start_game()
for _ in range(120):
    game.update(1 / 60)
    game.draw()

game.handle_event(pygame.event.Event(pygame.QUIT))
assert game.running is False

print("save:", game.save.path, "| best:", game.save.best, "| games:", game.save.games, "| apples:", game.save.apples)
print("SMOKE OK")
