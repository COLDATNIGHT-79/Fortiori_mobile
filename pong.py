
import pygame
import math
import random
import config

class PongGame:
    """
    Manages the state and logic for the Fortiori Pong mini-game Easter egg.
    """
    # MODIFIED: The __init__ method now accepts the stats manager
    def __init__(self, font, stats_manager):
        self.font = font
        self.stats_manager = stats_manager  # Keep a reference to the stats object
        self.score = 0

        # Game elements
        self.paddle_surf = self.font.render('i', True, (255, 255, 255))
        self.ball_surf = self.font.render('o', True, (255, 255, 255))
        
        paddle_margin = 80
        self.player_paddle = self.paddle_surf.get_rect(center=(paddle_margin, config.VIRTUAL_HEIGHT / 2))
        self.cpu_paddle = self.paddle_surf.get_rect(center=(config.VIRTUAL_WIDTH - paddle_margin, config.VIRTUAL_HEIGHT / 2))
        
        self.ball_velocity = [0, 0]
        self.cpu_speed = 5.5
        
        # Static text elements for the score display
        self.static_surf_l = self.font.render("F", True, (255, 255, 255))
        self.static_surf_mid = self.font.render("rt", True, (255, 255, 255))
        self.static_surf_r = self.font.render("r", True, (255, 255, 255))

        self.reset_ball()

    def reset_ball(self):
        """Resets the ball to the center with a new random velocity."""
        self.ball = self.ball_surf.get_rect(center=(config.VIRTUAL_WIDTH / 2, config.VIRTUAL_HEIGHT / 2))
        
        speed = 7
        angle = random.choice([random.uniform(-math.pi / 6, math.pi / 6), 
                               random.uniform(5 * math.pi / 6, 7 * math.pi / 6)])
        self.ball_velocity = [math.cos(angle) * speed, math.sin(angle) * speed]

    def update(self, mouse_pos, dt):
        """Updates the game state. Returns ('GAME_OVER', score) if the player loses."""
        time_scale = dt / 16.667

        self.player_paddle.centery = mouse_pos[1]
        self.player_paddle.top = max(0, min(self.player_paddle.top, config.VIRTUAL_HEIGHT - self.player_paddle.height))

        if abs(self.cpu_paddle.centery - self.ball.centery) > self.cpu_speed:
            if self.cpu_paddle.centery < self.ball.centery: self.cpu_paddle.y += self.cpu_speed * time_scale
            if self.cpu_paddle.centery > self.ball.centery: self.cpu_paddle.y -= self.cpu_speed * time_scale
        self.cpu_paddle.top = max(0, min(self.cpu_paddle.top, config.VIRTUAL_HEIGHT - self.cpu_paddle.height))
        
        self.ball.x += self.ball_velocity[0] * time_scale
        self.ball.y += self.ball_velocity[1] * time_scale

        if self.ball.top <= 0 or self.ball.bottom >= config.VIRTUAL_HEIGHT:
            self.ball_velocity[1] *= -1
        
        if self.ball.colliderect(self.player_paddle) and self.ball_velocity[0] < 0:
            self.score += 1 # Score when the player hits the ball
            
            # MODIFIED: This line updates the stats manager in real-time
            self.stats_manager.update_pong_score(self.score)
            
            if self.score > 99999: self.score = 0
            self.ball_velocity[0] *= -1.05
            delta_y = (self.ball.centery - self.player_paddle.centery) / (self.player_paddle.height / 2)
            self.ball_velocity[1] += delta_y * 2
        
        if self.ball.colliderect(self.cpu_paddle) and self.ball_velocity[0] > 0:
            self.ball_velocity[0] *= -1.05
            delta_y = (self.ball.centery - self.cpu_paddle.centery) / (self.cpu_paddle.height / 2)
            self.ball_velocity[1] += delta_y * 2

        if self.ball.right < 0:
            return 'GAME_OVER', self.score
        elif self.ball.left > config.VIRTUAL_WIDTH:
            self.reset_ball()
        
        speed = math.hypot(*self.ball_velocity)
        if speed > 18:
            self.ball_velocity = [v * (18 / speed) for v in self.ball_velocity]
        
        return None # Game continues

    def draw(self, surface):
        """Draws all Pong game elements to the screen."""
        surface.blit(self.paddle_surf, self.player_paddle)
        surface.blit(self.paddle_surf, self.cpu_paddle)
        surface.blit(self.ball_surf, self.ball)

        # --- Draw Score Text ---
        if self.score == 0:
            score_surf = self.font.render("o", True, (255, 255, 255))
        else:
            score_surf = self.font.render(str(self.score), True, (255, 255, 255))
        
        # Layout: F [score] rt   r
        padding = self.font.size(" ")[0]
        total_width = (self.static_surf_l.get_width() + padding +
                       score_surf.get_width() + padding +
                       self.static_surf_mid.get_width() + padding*2 +
                       self.static_surf_r.get_width())

        current_x = (config.VIRTUAL_WIDTH - total_width) / 2
        # Lowered the text from 50 to 80 to move it down the screen
        text_y = 80
        
        surface.blit(self.static_surf_l, (current_x, text_y))
        current_x += self.static_surf_l.get_width() + padding
        
        surface.blit(score_surf, (current_x, text_y))
        current_x += score_surf.get_width() + padding
        
        surface.blit(self.static_surf_mid, (current_x, text_y))
        current_x += self.static_surf_mid.get_width() + padding*2
        
        surface.blit(self.static_surf_r, (current_x, text_y))
