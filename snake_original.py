# ----------SNAKE GAME----------
# Import necessary libraries
import pygame
import random # Generates random position for the food

# ----------GAME SETUP----------
# Set pygame and game parameters
pygame.init() # Initializes pygame modules

WIDTH = 600
HEIGHT = 400
CELL_SIZE = 20 # Size of each segment of the grid
FPS = 10 # Game loop iteration speed
MAX_FPS = 30 # Max FPS for game loop

# Game colors defined
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GREEN = (70, 200, 90)
RED = (230, 60, 70)

# Initialize the game window and timer
screen = pygame.display.set_mode((WIDTH, HEIGHT)) # Creates the game window
pygame.display.set_caption("Snake Game")

clock = pygame.time.Clock() # Helps regulate the game loop

# Fonts for displaying score and game messages
font = pygame.font.Font(None, 30)
message_font = pygame.font.Font(None, 40)
small_font = pygame.font.Font(None, 24)

# ----------FUNCTIONS----------
# Function for generating the food
def create_food(snake):
    free_cells = [
        # Coordinates
        [x, y]
        # Window grid
        for x in range(0, WIDTH, CELL_SIZE)
        for y in range(0, HEIGHT, CELL_SIZE)
        # Checks if the snake is in the grid cell
        if [x, y] not in snake
    ]

    # Positions the fruit on a random free cell
    return random.choice(free_cells) if free_cells else None

# Function to reset the game
def reset_game():
    # Creates a snake with 3 segments
    snake = [
        [120, 100],
        [100, 100],
        [80, 100]
    ]
    # Initial direction to the right 
    direction = (CELL_SIZE, 0)
    food = create_food(snake)
    score = 0
    game_over = "won" if food is None else None

    return snake, direction, food, score, game_over


snake, direction, food, score, game_over = reset_game()
running = True # Depends on the game loop

# ----------KEYBOARD EVENTS----------
# Main game loop
while running:
    direction_changed = False

    # Handles events (keyboard and window)
    for event in pygame.event.get():
        # Stops the loop if user closes the window
        if event.type == pygame.QUIT:
            running = False

        # Arrow keys handling and conditions to prevent strange movements
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

            elif game_over is not None and event.key == pygame.K_RETURN:
                snake, direction, food, score, game_over = reset_game()

            elif game_over is None:
                if (
                    (event.key == pygame.K_UP or event.key == pygame.K_w)
                    and direction != (0, CELL_SIZE)
                    and not direction_changed
                ):
                    direction = (0, -CELL_SIZE)
                    direction_changed = True

                elif (
                    (event.key == pygame.K_DOWN or event.key == pygame.K_s)
                    and direction != (0, -CELL_SIZE)
                    and not direction_changed
                ):
                    direction = (0 , CELL_SIZE)
                    direction_changed = True

                elif (
                    (event.key == pygame.K_LEFT or event.key == pygame.K_a)
                    and direction != (CELL_SIZE, 0)
                    and not direction_changed
                ):
                    direction = (-CELL_SIZE, 0)
                    direction_changed = True

                elif (
                    (event.key == pygame.K_RIGHT or event.key == pygame.K_d)
                    and direction != (-CELL_SIZE, 0)
                    and not direction_changed
                ):
                    direction = (CELL_SIZE, 0)
                    direction_changed = True

    # Stops the loop if "running" is False so the rest of the code doesn't excecute
    if not running:
        break

    # New head position is calculated by adding the direction to the current coordinates
    if game_over is None:
        new_head = [
            snake[0][0] + direction[0], 
            snake[0][1] + direction[1]
        ]

        # New head added at the beginning of the list
        snake.insert(0, new_head)

        # Score incremented if snake eats and new food created
        if food is not None and new_head == food:
            score += 1
            food = create_food(snake)

            if food is None:
                game_over = "won"

        # If the snake doesn't eat, the last segment is removed to maintain its length
        else:
            snake.pop()

        # Checks if the snakes hits the wall or itself ending the game
        if (
            new_head[0] < 0
            or new_head[0] >= WIDTH
            or new_head[1] < 0
            or new_head[1] >= HEIGHT
        ):
            game_over = "lost"

        elif new_head in snake[1:]:
            game_over = "lost"

    # ----------DRAWING----------
    # Fills the screen and clears the previous frame
    screen.fill(BLACK)

    # Renders the snake and food segments on the screen
    for segment in snake:
        pygame.draw.rect(
            screen,
            GREEN,
            (segment[0], segment[1], CELL_SIZE, CELL_SIZE)
        )

    if food is not None:
        pygame.draw.rect(
            screen,
            RED,
            (food[0], food[1], CELL_SIZE, CELL_SIZE)
        )

    # Creates text surfaces for the score and game messages
    score_text = font.render(f"Score: {score}", True, WHITE)
    # Places those surfaces on the screen at specified coordinates
    screen.blit(score_text, (10 ,10))

    # Checks if we are in the game over state and display the appropriate message
    if game_over is not None:
        if game_over == "won":
            message = "You win!"
        else:
            message = "Game Over!"

        message_text = message_font.render(message, True, RED)
        restart_text = small_font.render(
            "Press Enter to restart",
            True,
            WHITE
            )

        screen.blit(
            message_text,
            message_text.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 - 20)
            )
        )

        screen.blit(
            restart_text,
            restart_text.get_rect(
                center=(WIDTH // 2, HEIGHT // 2 + 20)
            )
        )


    if score < MAX_FPS:
        if FPS % 5 == 0:
            FPS += 2
        

    # Updates the visible window with the new frame
    pygame.display.flip()
    # Limits the game loop speed (increase to make the game faster and viceversa)
    clock.tick(FPS)

# Releases all pygame recources 
pygame.quit()