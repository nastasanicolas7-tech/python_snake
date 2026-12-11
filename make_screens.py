import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import snake_deluxe as sd


def key(k):
    return pygame.event.Event(pygame.KEYDOWN, key=k)


game = sd.Game()

for _ in range(60):
    game.update(1 / 60)
game.draw()
pygame.image.save(game.screen, "shot_menu.png")

game.start_game()
game.food = sd.Food((12, 10), False, 0.0)
game.powerup = sd.PowerUp((20, 6), "ghost", 9.0)
game.effects["x2"] = 5.0
game.combo = 5
game.last_eat = game.time
game.snake = [(x, 10) for x in range(12, 4, -1)]
game.prev_snake = game.snake[:]
game.move_timer = 0.06
for _ in range(6):
    game.update(1 / 60)
game.add_popup(300, 150, "+20", (240, 80, 90))
game.draw()
pygame.image.save(game.screen, "shot_play.png")

game.snake = [(sd.GRID_W - 1, 5), (sd.GRID_W - 2, 5), (sd.GRID_W - 3, 5)]
game.prev_snake = game.snake[:]
game.direction = (1, 0)
game.move_timer = 0.0
game.update(0.3)
for _ in range(80):
    game.update(1 / 60)
game.score = 180
game.draw()
pygame.image.save(game.screen, "shot_gameover.png")

print("screens saved")
