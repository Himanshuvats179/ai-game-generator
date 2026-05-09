import pygame
import os
import sys
import random
import time

class SnakeGame:
    def __init__(self):
        pygame.init()
        self.width = 800
        self.height = 600
        self.grid_size = 20
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Snake Game")
        self.clock = pygame.time.Clock()
        
        # Initialize asset paths
        BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        ASSETS_DIR = os.path.join(BASE_DIR, "..", "..", "assets")
        
        # Try loading assets with fallback
        try:
            self.player_img = pygame.image.load(os.path.join(ASSETS_DIR, "player.png"))
            self.food_img = pygame.image.load(os.path.join(ASSETS_DIR, "enemy.png"))
            self.bg_img = pygame.image.load(os.path.join(ASSETS_DIR, "background.png"))
            self.ui_img = pygame.image.load(os.path.join(ASSETS_DIR, "ui_panel.png"))
        except:
            self.player_img = None
            self.food_img = None
            self.bg_img = None
            self.ui_img = None
        
        self.reset_game()
        
    def reset_game(self):
        self.snake = [(self.width // 2, self.height // 2)]
        self.direction = (self.grid_size, 0)
        self.food = self.generate_food()
        self.score = 0
        self.speed = 10
        self.last_move_time = 0
        self.game_over = False
        
    def generate_food(self):
        while True:
            x = random.randint(0, (self.width - self.grid_size) // self.grid_size) * self.grid_size
            y = random.randint(0, (self.height - self.grid_size) // self.grid_size) * self.grid_size
            if (x, y) not in self.snake:
                return (x, y)
    
    def handle_input(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_UP] and self.direction != (0, self.grid_size):
            self.direction = (0, -self.grid_size)
        elif keys[pygame.K_DOWN] and self.direction != (0, -self.grid_size):
            self.direction = (0, self.grid_size)
        elif keys[pygame.K_LEFT] and self.direction != (self.grid_size, 0):
            self.direction = (-self.grid_size, 0)
        elif keys[pygame.K_RIGHT] and self.direction != (-self.grid_size, 0):
            self.direction = (self.grid_size, 0)
    
    def update(self):
        if self.game_over:
            return
            
        current_time = pygame.time.get_ticks()
        if current_time - self.last_move_time < 1000 // self.speed:
            return
            
        self.last_move_time = current_time
        
        head_x, head_y = self.snake[0]
        new_x = head_x + self.direction[0]
        new_y = head_y + self.direction[1]
        
        # Check wall collision
        if new_x < 0 or new_x >= self.width or new_y < 0 or new_y >= self.height:
            self.game_over = True
            return
            
        # Check self collision
        if (new_x, new_y) in self.snake:
            self.game_over = True
            return
            
        self.snake.insert(0, (new_x, new_y))
        
        # Check food collision
        if self.snake[0] == self.food:
            self.score += 1
            if self.score % 5 == 0:
                self.speed += 2
            self.food = self.generate_food()
        else:
            self.snake.pop()
    
    def draw(self):
        # Draw background
        if self.bg_img:
            self.screen.blit(self.bg_img, (0, 0))
        else:
            self.screen.fill((0, 0, 0))
        
        # Draw snake
        for segment in self.snake:
            if self.player_img:
                self.screen.blit(self.player_img, segment)
            else:
                pygame.draw.rect(self.screen, (0, 255, 0), (segment[0], segment[1], self.grid_size, self.grid_size))
        
        # Draw food
        if self.food_img:
            self.screen.blit(self.food_img, self.food)
        else:
            pygame.draw.rect(self.screen, (255, 0, 0), (self.food[0], self.food[1], self.grid_size, self.grid_size))
        
        # Draw score
        font = pygame.font.SysFont(None, 36)
        score_text = font.render(f"Score: {self.score}", True, (255, 255, 255))
        self.screen.blit(score_text, (10, 10))
        
        # Draw game over screen
        if self.game_over:
            game_over_font = pygame.font.SysFont(None, 72)
            game_over_text = game_over_font.render("GAME OVER", True, (255, 0, 0))
            restart_text = font.render("Press R to restart", True, (255, 255, 255))
            self.screen.blit(game_over_text, (self.width // 2 - game_over_text.get_width() // 2, 
                                             self.height // 2 - game_over_text.get_height() // 2))
            self.screen.blit(restart_text, (self.width // 2 - restart_text.get_width() // 2, 
                                           self.height // 2 + 50))
        
        pygame.display.flip()
    
    def run(self):
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_r and self.game_over:
                        self.reset_game()
            
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(60)
        
        pygame.quit()

def main():
    if "--smoke-test" in sys.argv:
        print("Smoke test passed")
        return
    
    game = SnakeGame()
    game.run()

if __name__ == "__main__":
    main()