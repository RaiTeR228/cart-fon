import arcade
import os

SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
SCREEN_TITLE = "Пример анимации в Arcade"

class AnimatedSprite(arcade.Sprite):
    def __init__(self, scale=1.0):
        super().__init__(scale=scale)
        
        # Загружаем текстуры для анимации
        self.walk_textures = []
        for i in range(8):
            texture = arcade.load_texture(f"p_{i}.png")
            self.walk_textures.append(texture)
            
        self.current_texture = 0
        self.texture = self.walk_textures[self.current_texture]
        self.animation_time = 0.0
        
    def update_animation(self, delta_time: float = 1/60):
        # Обновляем анимацию
        self.animation_time += delta_time
        if self.animation_time >= 0.1:  # Меняем кадр каждые 0.1 секунды
            self.animation_time = 0
            self.current_texture += 1
            if self.current_texture >= len(self.walk_textures):
                self.current_texture = 0
            self.texture = self.walk_textures[self.current_texture]

class MyGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        
        arcade.set_background_color(arcade.color.AMAZON)
        
        self.player = None
        self.scene = None
        
    def setup(self):
        self.scene = arcade.Scene()
        
        # Создаем анимированного спрайта
        self.player = AnimatedSprite(scale=0.5)
        self.player.center_x = SCREEN_WIDTH // 2
        self.player.center_y = SCREEN_HEIGHT // 2
        self.scene.add_sprite("Player", self.player)
        
    def on_draw(self):
        self.clear()
        self.scene.draw()
        
    def on_update(self, delta_time):
        self.scene.update(delta_time)
        self.scene.update_animation(delta_time)
        
    def on_key_press(self, key, modifiers):
        if key == arcade.key.LEFT:
            self.player.change_x = -5
        elif key == arcade.key.RIGHT:
            self.player.change_x = 5
        elif key == arcade.key.UP:
            self.player.change_y = 5
        elif key == arcade.key.DOWN:
            self.player.change_y = -5
            
    def on_key_release(self, key, modifiers):
        if key in (arcade.key.LEFT, arcade.key.RIGHT):
            self.player.change_x = 0
        elif key in (arcade.key.UP, arcade.key.DOWN):
            self.player.change_y = 0

def main():
    window = MyGame()
    window.setup()
    arcade.run()

if __name__ == "__main__":
    main()