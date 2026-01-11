import pygame
import random
import sys
import os
import json
import math
from pygame.locals import *
from enum import Enum
from typing import List, Dict, Tuple, Optional

# Инициализация Pygame
pygame.init()
pygame.mixer.init()

# =============================================
# КОНСТАНТЫ И НАСТРОЙКИ
# =============================================
class GameState(Enum):
    MENU = 0
    GAME = 1
    SETTINGS = 2
    GAME_OVER = 3
    COLLECTION = 4
    CRAFTING = 5

# Настройки экрана
SCREEN_WIDTH, SCREEN_HEIGHT = 1024, 768
FPS = 60

# Цвета
COLORS = {
    "WHITE": (255, 255, 255),
    "BLACK": (0, 0, 0),
    "RED": (255, 0, 0),
    "GREEN": (0, 255, 0),
    "BLUE": (0, 0, 255),
    "YELLOW": (255, 255, 0),
    "GRAY": (150, 150, 150),
    "DARK_GRAY": (70, 70, 70),
    "LIGHT_BLUE": (100, 100, 255),
    "PURPLE": (160, 32, 240),
    "ORANGE": (255, 165, 0),
    "GOLD": (255, 215, 0),
    "STONE": (100, 100, 100),
    "DIRT": (139, 69, 19)
}

# Пути к ресурсам
ASSETS_DIR = "assets"
IMAGES_DIR = os.path.join(ASSETS_DIR, "cards")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")
SAVES_DIR = "saves"

# Создание директорий, если их нет
os.makedirs(SAVES_DIR, exist_ok=True)
os.makedirs(IMAGES_DIR, exist_ok=True)
os.makedirs(SOUNDS_DIR, exist_ok=True)
os.makedirs(FONTS_DIR, exist_ok=True)

# =============================================
# КЛАСС ДЛЯ ЗАГРУЗКИ РЕСУРСОВ
# =============================================
class AssetManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._loaded_images = {}
            cls._instance._loaded_sounds = {}
            cls._instance._loaded_fonts = {}
        return cls._instance
    
    def load_image(self, name: str, path: str, size: Tuple[int, int] = None) -> pygame.Surface:
        """Загружает изображение с диска или возвращает уже загруженное"""
        key = f"{name}_{size}" if size else name
        
        if key not in self._loaded_images:
            try:
                img = pygame.image.load(path).convert_alpha()
                if size:
                    img = pygame.transform.scale(img, size)
                self._loaded_images[key] = img
            except Exception as e:
                print(f"Ошибка загрузки изображения {path}: {e}")
                surf = pygame.Surface(size if size else (150, 150))
                surf.fill(COLORS["GRAY"])
                self._loaded_images[key] = surf
                
        return self._loaded_images[key]
    
    def load_sound(self, name: str, path: str) -> pygame.mixer.Sound:
        """Загружает звук с диска"""
        if name not in self._loaded_sounds:
            try:
                self._loaded_sounds[name] = pygame.mixer.Sound(path)
            except Exception as e:
                print(f"Ошибка загрузки звука {path}: {e}")
                # Создаем пустой звук, чтобы избежать ошибок
                self._loaded_sounds[name] = pygame.mixer.Sound(buffer=bytes(44))
                
        return self._loaded_sounds[name]
    
    def load_font(self, name: str, path: str, size: int) -> pygame.font.Font:
        """Загружает шрифт с диска"""
        key = f"{name}_{size}"
        
        if key not in self._loaded_fonts:
            try:
                self._loaded_fonts[key] = pygame.font.Font(path, size)
            except Exception as e:
                print(f"Ошибка загрузки шрифта {path}: {e}")
                self._loaded_fonts[key] = pygame.font.SysFont('arial', size)
                
        return self._loaded_fonts[key]
    

# =============================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# =============================================
def lerp(a: float, b: float, t: float) -> float:
    """Линейная интерполяция"""
    return a + (b - a) * t

def ease_out_quad(x: float) -> float:
    """Функция плавности для анимаций"""
    return 1 - (1 - x) * (1 - x)

# =============================================
# КЛАСС ДЛЯ ЧАСТИЦ
# =============================================
class Particle:
    def __init__(self, x: int, y: int, color: Tuple[int, int, int], 
                 velocity: Tuple[float, float], lifetime: float):
        self.x = x
        self.y = y
        self.color = color
        self.vx, self.vy = velocity
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        self.size = random.randint(2, 5)
        
    def update(self, dt: float) -> bool:
        """Обновляет частицу, возвращает True если частица умерла"""
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 0.1  # Гравитация
        self.lifetime -= dt
        return self.lifetime <= 0
        
    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает частицу"""
        alpha = int(255 * (self.lifetime / self.max_lifetime))
        color = (*self.color[:3], alpha)
        size = int(self.size * (self.lifetime / self.max_lifetime))
        if size < 1: size = 1
        
        particle_surf = pygame.Surface((size*2, size*2), pygame.SRCALPHA)
        pygame.draw.circle(particle_surf, color, (size, size), size)
        surface.blit(particle_surf, (int(self.x) - size, int(self.y) - size))


# =============================================
# КЛАСС ДЛЯ ЧАСТИЧНЫХ СИСТЕМ
# =============================================
class ParticleSystem:
    def __init__(self):
        self.particles: List[Particle] = []
        
    def add_particles(self, x: int, y: int, color: Tuple[int, int, int], 
                     count: int = 10, speed: float = 2.0, lifetime: float = 1.0):
        """Добавляет взрыв частиц"""
        for _ in range(count):
            angle = random.uniform(0, math.pi * 2)
            velocity = (
                math.cos(angle) * random.uniform(0.5, 1.5) * speed,
                math.sin(angle) * random.uniform(0.5, 1.5) * speed
            )
            self.particles.append(
                Particle(x, y, color, velocity, random.uniform(lifetime*0.5, lifetime*1.5))
            )
            
    def update(self, dt: float) -> None:
        """Обновляет все частицы"""
        for particle in self.particles[:]:
            if particle.update(dt):
                self.particles.remove(particle)
                
    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает все частицы"""
        for particle in self.particles:
            particle.draw(surface)


# =============================================
# КЛАСС КНОПКИ
# =============================================
class Button:
    def __init__(self, x: int, y: int, width: int, height: int, 
                 text: str, color: Tuple[int, int, int], 
                 hover_color: Tuple[int, int, int],
                 text_color: Tuple[int, int, int] = COLORS["BLACK"],
                 border_radius: int = 5,
                 block_style: bool = True):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.border_radius = border_radius
        self.is_hovered = False
        self.block_style = block_style
        self.font = AssetManager().load_font("button_font", os.path.join(FONTS_DIR, "Minecraftia-Regular.ttf"), 24)
        self.click_effect = False
        self.click_time = 0
        
    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает кнопку на поверхности"""
        # Эффект нажатия
        offset = 0
        if self.click_effect:
            offset = 2
            if pygame.time.get_ticks() - self.click_time > 100:
                self.click_effect = False
        
        # Блоковый стиль (как в Minecraft)
        if self.block_style:
            # Основной блок
            pygame.draw.rect(surface, self.hover_color if self.is_hovered else self.color, 
                           (self.rect.x + offset, self.rect.y + offset, self.rect.width, self.rect.height))
            # Темные границы
            pygame.draw.rect(surface, (self.color[0]//2, self.color[1]//2, self.color[2]//2), 
                           (self.rect.x + offset, self.rect.y + offset, self.rect.width, self.rect.height), 3)
            # Светлые границы
            pygame.draw.line(surface, (min(255, self.color[0]+50), min(255, self.color[1]+50), min(255, self.color[2]+50)),
                            (self.rect.x + offset, self.rect.y + offset),
                            (self.rect.x + offset + self.rect.width, self.rect.y + offset), 2)
            pygame.draw.line(surface, (min(255, self.color[0]+50), min(255, self.color[1]+50), min(255, self.color[2]+50)),
                            (self.rect.x + offset, self.rect.y + offset),
                            (self.rect.x + offset, self.rect.y + offset + self.rect.height), 2)
        else:
            # Обычный стиль
            color = self.hover_color if self.is_hovered else self.color
            pygame.draw.rect(surface, color, 
                           (self.rect.x + offset, self.rect.y + offset, self.rect.width, self.rect.height), 
                           border_radius=self.border_radius)
            pygame.draw.rect(surface, COLORS["BLACK"], 
                           (self.rect.x + offset, self.rect.y + offset, self.rect.width, self.rect.height), 
                           2, border_radius=self.border_radius)
        
        # Текст
        text_surf = self.font.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=(self.rect.centerx + offset, self.rect.centery + offset))
        surface.blit(text_surf, text_rect)
        
    def check_hover(self, pos: Tuple[int, int]) -> bool:
        """Проверяет, находится ли курсор над кнопкой"""
        self.is_hovered = self.rect.collidepoint(pos)
        return self.is_hovered
        
    def is_clicked(self, event: pygame.event.Event) -> bool:
        """Проверяет, была ли кнопка нажата"""
        if event.type == MOUSEBUTTONDOWN and event.button == 1 and self.is_hovered:
            self.click_effect = True
            self.click_time = pygame.time.get_ticks()
            return True
        return False

# =============================================
# КЛАСС КАРТЫ
# =============================================
class Card:
    def __init__(self, card_id: str, name: str, damage: int, health: int, 
                 image_path: str, rarity: str = "common", ability: str = None):
        self.id = card_id
        self.name = name
        self.damage = damage
        self.health = health
        self.max_health = health
        self.rarity = rarity
        self.ability = ability
        self.image = AssetManager().load_image(f"card_{card_id}", image_path, (150, 150))
        self.rect = self.image.get_rect()
        self.is_selected = False
        self.is_highlighted = False
        self.anim_frame = 0
        self.current_scale = 1.0
        self.shake_offset = 0
        self.damage_taken = 0
        self.damage_alpha = 0
        self.level = 1
        self.xp = 0
        

    def update(self, dt: float) -> None:
        """Обновляет анимации карты"""
        # Анимация "дыхания"
        self.anim_frame += dt * 0.1
        self.current_scale = 1.0 + 0.02 * math.sin(self.anim_frame)
        
        # Эффект тряски при низком здоровье
        if self.health < self.max_health // 2:
            self.shake_offset = random.randint(-1, 1)
        else:
            self.shake_offset = 0
            
        # Эффект полученного урона
        if self.damage_taken > 0:
            self.damage_alpha = max(0, self.damage_alpha - dt * 2)
            if self.damage_alpha <= 0:
                self.damage_taken = 0

    def draw(self, surface: pygame.Surface, x: int, y: int) -> None:
        """Отрисовывает карту на поверхности с эффектами"""
        x += self.shake_offset
        y += self.shake_offset
        
        # Масштабирование для анимации
        scaled_width = int(150 * self.current_scale)
        scaled_height = int(150 * self.current_scale)
        offset_x = (150 - scaled_width) // 2
        offset_y = (150 - scaled_height) // 2
        
        scaled_img = pygame.transform.scale(self.image, (scaled_width, scaled_height))
        surface.blit(scaled_img, (x + offset_x, y + offset_y))
        
        # Рамка в зависимости от редкости
        rarity_colors = {
            "common": COLORS["GRAY"],
            "rare": COLORS["BLUE"],
            "epic": COLORS["PURPLE"],
            "legendary": COLORS["GOLD"]
        }
        border_color = rarity_colors.get(self.rarity, COLORS["GRAY"])
        border_width = 3 if not (self.is_selected or self.is_highlighted) else 5
        
        pygame.draw.rect(surface, border_color, (x, y, 150, 150), border_width)
        
        # Эффекты для редких карт
        if self.rarity == "epic":
            # Фиолетовые частицы по краям
            for i in range(4):
                angle = self.anim_frame + i * math.pi / 2
                px = x + 75 + int(math.cos(angle) * 70)
                py = y + 75 + int(math.sin(angle) * 70)
                pygame.draw.circle(surface, (160, 32, 240), (px, py), 3)
                
        elif self.rarity == "legendary":
            # Золотая аура
            glow = pygame.Surface((154, 154), pygame.SRCALPHA)
            radius = int(10 * abs(math.sin(self.anim_frame * 2)))
            pygame.draw.circle(glow, (255, 215, 0, 50), (77, 77), radius + 70)
            surface.blit(glow, (x-2, y-2))
        
        # Отображение характеристик
        font = AssetManager().load_font("card_font", os.path.join(FONTS_DIR, "Minecraftia-Regular.ttf"), 18)
        
        # Фон для текста
        text_bg = pygame.Surface((150, 30))
        text_bg.set_alpha(180)
        text_bg.fill(COLORS["DARK_GRAY"])
        surface.blit(text_bg, (x, y + 120))
        
        # Урон
        damage_text = font.render(f"⚔{self.damage}", True, COLORS["RED"])
        surface.blit(damage_text, (x + 10, y + 120))
        
        # Здоровье
        health_color = COLORS["GREEN"] if self.health > self.max_health * 0.5 else COLORS["ORANGE"] if self.health > self.max_health * 0.25 else COLORS["RED"]
        health_text = font.render(f"❤{self.health}/{self.max_health}", True, health_color)
        surface.blit(health_text, (x + 80, y + 120))
        
        # Уровень
        level_text = font.render(f"Lv.{self.level}", True, COLORS["WHITE"])
        surface.blit(level_text, (x + 10, y + 5))
        
        # Отображение полученного урона
        if self.damage_taken > 0:
            damage_font = AssetManager().load_font("damage_font", os.path.join(FONTS_DIR, "Minecraftia-Regular.ttf"), 24)
            damage_surf = damage_font.render(f"-{self.damage_taken}", True, (255, 0, 0, int(self.damage_alpha * 255)))
            damage_surf.set_alpha(int(self.damage_alpha * 255))
            surface.blit(damage_surf, (x + 50, y + 50))
            
        # Выделение
        if self.is_selected:
            pygame.draw.rect(surface, COLORS["YELLOW"], (x, y, 150, 150), 3)
        elif self.is_highlighted:
            glow = pygame.Surface((156, 156), pygame.SRCALPHA)
            pygame.draw.rect(glow, (100, 100, 255, 50), (0, 0, 156, 156), 5)
            surface.blit(glow, (x-3, y-3))
            
    def can_beat(self, other_card: 'Card') -> bool:
        """Определяет, может ли эта карта победить другую"""
        if self.damage > other_card.health:
            return True
        elif self.damage == other_card.health:
            return random.random() > 0.5
        return False
    
    def take_damage(self, damage: int) -> None:
        """Наносит урон карте с эффектом"""
        self.health -= damage
        self.damage_taken = damage
        self.damage_alpha = 1.0
        if self.health < 0:
            self.health = 0
            
    def add_xp(self, amount: int) -> None:
        """Добавляет опыт карте"""
        self.xp += amount
        if self.xp >= 100:
            self.level_up()
            
    def level_up(self) -> None:
        """Улучшает карту"""
        self.level += 1
        self.xp = 0
        self.damage += 1
        self.max_health += 5
        self.health = self.max_health
            
    def is_alive(self) -> bool:
        """Проверяет, жива ли карта"""
        return self.health > 0
    
    def to_dict(self) -> Dict:
        """Возвращает словарь с данными карты"""
        return {
            "id": self.id,
            "name": self.name,
            "damage": self.damage,
            "health": self.health,
            "max_health": self.max_health,
            "rarity": self.rarity,
            "ability": self.ability
        }

# =============================================
# КЛАСС ИГРОКА
# =============================================
class Player:
    def __init__(self, name: str, health: int = 100):
        self.name = name
        self.max_health = health
        self.health = health
        self.hand: List[Card] = []
        self.selected_card: Optional[Card] = None
        self.deck: List[Card] = []
        self.collection: List[Card] = []
        
    def draw_hand(self, surface: pygame.Surface, x: int, y: int, 
                 card_spacing: int = 180, show_cards: bool = True) -> None:
        """Отрисовывает руку игрока"""
        for i, card in enumerate(self.hand):
            card_x = x + i * card_spacing
            card_y = y
            if show_cards:
                card.draw(surface, card_x, card_y)
            else:
                # Рисуем рубашку карты
                card_back = AssetManager().load_image("card_back", os.path.join(IMAGES_DIR, "card_back.png"), (150, 150))
                surface.blit(card_back, (card_x, card_y))
                
    def select_card(self, card: Card) -> None:
        """Выбирает карту"""
        if card in self.hand:
            # Снимаем выделение со всех карт
            for c in self.hand:
                c.is_selected = False
                
            self.selected_card = card
            card.is_selected = True
            
    def deselect_card(self) -> None:
        """Снимает выбор с карты"""
        if self.selected_card:
            self.selected_card.is_selected = False
            self.selected_card = None
            
    def take_damage(self, damage: int) -> None:
        """Наносит урон игроку"""
        self.health -= damage
        if self.health < 0:
            self.health = 0
            
    def is_alive(self) -> bool:
        """Проверяет, жив ли игрок"""
        return self.health > 0
    
    def add_to_collection(self, card: Card) -> None:
        """Добавляет карту в коллекцию"""
        self.collection.append(card)
        
    def build_deck(self, card_ids: List[str], all_cards: List[Card]) -> None:
        """Создает колоду из ID карт"""
        self.deck = []
        for card_id in card_ids:
            for card in all_cards:
                if card.id == card_id:
                    self.deck.append(card)
                    break

# =============================================
# КЛАСС БОТА
# =============================================
class Bot(Player):
    def __init__(self, name: str, health: int = 100, difficulty: str = "medium"):
        super().__init__(name, health)
        self.difficulty = difficulty
        self.exchange_counter = 0
        
    def choose_card(self, player_card: Optional[Card]) -> None:
        """Выбирает карту в зависимости от сложности"""
        if not self.hand:
            return
            
        if self.difficulty == "easy":
            self.selected_card = random.choice(self.hand)
        elif self.difficulty == "medium":
            self._medium_ai(player_card)
        else:
            self._hard_ai(player_card)
            
        # Обмен карт у бота
        self._handle_card_exchange()
        
    def _medium_ai(self, player_card: Optional[Card]) -> None:
        """Стратегия для средней сложности"""
        if player_card:
            # Ищем карты, которые могут победить карту игрока
            winning_cards = [card for card in self.hand if card.can_beat(player_card)]
            if winning_cards:
                self.selected_card = random.choice(winning_cards)
                return
                
        # Если нет выигрышных карт, выбираем случайную
        self.selected_card = random.choice(self.hand)
        
    def _hard_ai(self, player_card: Optional[Card]) -> None:
        """Стратегия для высокой сложности"""
        if not player_card:
            # Если игрок еще не выбрал карту, выбираем самую сильную
            self.selected_card = max(self.hand, key=lambda x: x.damage + x.health)
            return
            
        # Оцениваем все карты
        best_card = None
        best_score = -float('inf')
        
        for card in self.hand:
            score = 0
            
            # Бонус за возможность победить карту игрока
            if card.can_beat(player_card):
                score += 20
                
            # Штраф за возможность проиграть
            if player_card.can_beat(card):
                score -= 10
                
            # Учитываем силу карты
            score += card.damage * 0.7
            score += card.health * 0.3
            
            # Учитываем разницу в силе
            score += (card.damage - player_card.damage) * 0.5
            score += (card.health - player_card.health) * 0.3
            
            if score > best_score:
                best_score = score
                best_card = card
                
        self.selected_card = best_card
        
    def _handle_card_exchange(self) -> None:
        """Обрабатывает обмен карт у бота"""
        self.exchange_counter += 1
        
        if self.exchange_counter >= 3 and len(self.hand) > 0:
            # Бот решает, менять ли карту (30% chance)
            if random.random() < 0.3:
                card_to_replace = random.choice(self.hand)
                # В реальной игре здесь нужно получить карту из колоды обмена
                # Для примера просто удаляем карту
                self.hand.remove(card_to_replace)
                # Здесь должна быть логика добавления новой карты
                # new_card = exchange_deck.pop()
                # self.hand.append(new_card)
                
            self.exchange_counter = 0

# =============================================
# КЛАСС АНИМАЦИИ
# =============================================
class Animation:
    def __init__(self, duration: float = 0.5):
        self.duration = duration * 1000  # в миллисекундах
        self.start_time = pygame.time.get_ticks()
        self.done = False
        
    def update(self) -> bool:
        """Обновляет анимацию, возвращает True если анимация завершена"""
        elapsed = pygame.time.get_ticks() - self.start_time
        self.done = elapsed >= self.duration
        return self.done
        
    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает анимацию"""
        pass

class CardMoveAnimation(Animation):
    def __init__(self, card: Card, start_pos: Tuple[int, int], end_pos: Tuple[int, int], duration: float = 0.5):
        super().__init__(duration)
        self.card = card
        self.start_pos = start_pos
        self.end_pos = end_pos
        self.current_pos = list(start_pos)
        
    def update(self) -> bool:
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(elapsed / self.duration, 1.0)
        
        self.current_pos[0] = self.start_pos[0] + (self.end_pos[0] - self.start_pos[0]) * progress
        self.current_pos[1] = self.start_pos[1] + (self.end_pos[1] - self.start_pos[1]) * progress
        
        self.done = progress >= 1.0
        return self.done
        
    def draw(self, surface: pygame.Surface) -> None:
        self.card.draw(surface, int(self.current_pos[0]), int(self.current_pos[1]))

class CardAttackAnimation(Animation):
    def __init__(self, attacker: Card, target: Card, duration: float = 0.3):
        super().__init__(duration)
        self.attacker = attacker
        self.target = target
        self.attacker_original_pos = (attacker.rect.x, attacker.rect.y)
        self.target_pos = (target.rect.x, target.rect.y)
        
    def update(self) -> bool:
        elapsed = pygame.time.get_ticks() - self.start_time
        progress = min(elapsed / self.duration, 1.0)
        
        if progress < 0.5:
            # Движение к цели
            attack_progress = progress * 2
            self.attacker.rect.x = self.attacker_original_pos[0] + (self.target_pos[0] - self.attacker_original_pos[0]) * attack_progress
            self.attacker.rect.y = self.attacker_original_pos[1] + (self.target_pos[1] - self.attacker_original_pos[1]) * attack_progress
        else:
            # Возвращение назад
            return_progress = (progress - 0.5) * 2
            self.attacker.rect.x = self.target_pos[0] + (self.attacker_original_pos[0] - self.target_pos[0]) * return_progress
            self.attacker.rect.y = self.target_pos[1] + (self.attacker_original_pos[1] - self.target_pos[1]) * return_progress
            
        self.done = progress >= 1.0
        if self.done:
            self.attacker.rect.topleft = self.attacker_original_pos
            
        return self.done
        
    def draw(self, surface: pygame.Surface) -> None:
        self.attacker.draw(surface, self.attacker.rect.x, self.attacker.rect.y)

# =============================================
# КЛАСС МЕНЕДЖЕРА АНИМАЦИЙ
# =============================================
class AnimationManager:
    def __init__(self):
        self.animations: List[Animation] = []
        
    def add_animation(self, anim: Animation) -> None:
        """Добавляет новую анимацию"""
        self.animations.append(anim)
        
    def update(self) -> None:
        """Обновляет все анимации"""
        for anim in self.animations[:]:
            if anim.update():  # Если анимация завершена
                self.animations.remove(anim)
                
    def draw(self, surface: pygame.Surface) -> None:
        """Отрисовывает все анимации"""
        for anim in self.animations:
            anim.draw(surface)
            
    def is_animating(self) -> bool:
        """Проверяет, есть ли активные анимации"""
        return len(self.animations) > 0

# =============================================
# КЛАСС ИГРЫ
# =============================================
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Mine Card Game")
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = GameState.MENU
        self.assets = AssetManager()
        
        # Игровые объекты
        self.player = Player("Игрок")
        self.bot = Bot("Бот", difficulty="medium")
        self.deck: List[Card] = []
        self.exchange_deck: List[Card] = []
        self.animation_manager = AnimationManager()
        self.selected_card_index = -1
        
        # Настройки
        self.settings = {
            "music_volume": 0.5,
            "sound_volume": 0.7,
            "difficulty": "medium"
        }
        
        # Загрузка ресурсов
        self._load_assets()
        self._load_settings()
        
        # Создание кнопок
        self._create_buttons()
        # Создание карт
        self.all_cards = self._create_cards()
        # Создаем колоду
        self._initialize_deck()
        # Раздаем карты
        self._deal_cards()
        
    def _load_assets(self) -> None:
        """Загружает все необходимые ресурсы"""
        # Шрифты
        self.font_large = self.assets.load_font("large", os.path.join(FONTS_DIR, "Minecraftia-Regular.ttf"), 48)
        self.font_medium = self.assets.load_font("medium", os.path.join(FONTS_DIR, "Minecraftia-Regular.ttf"), 36)
        self.font_small = self.assets.load_font("small", os.path.join(FONTS_DIR, "Minecraftia-Regular.ttf"), 24)
        
        # Звуки
        self.sounds = {
            "card_play": self.assets.load_sound("card_play", os.path.join(SOUNDS_DIR, "card_play.wav")),
            "card_attack": self.assets.load_sound("card_attack", os.path.join(SOUNDS_DIR, "card_attack.wav")),
            "victory": self.assets.load_sound("victory", os.path.join(SOUNDS_DIR, "victory.wav")),
            "defeat": self.assets.load_sound("defeat", os.path.join(SOUNDS_DIR, "defeat.wav"))
        }
        
        # Изображения
        self.background = self.assets.load_image("background", os.path.join(IMAGES_DIR, "background.jpg"), (SCREEN_WIDTH, SCREEN_HEIGHT))
        
    def _load_settings(self) -> None:
        """Загружает настройки из файла"""
        try:
            with open(os.path.join(SAVES_DIR, "settings.json"), "r") as f:
                self.settings.update(json.load(f))
        except FileNotFoundError:
            print("Файл настроек не найден, используются настройки по умолчанию")
        except Exception as e:
            print(f"Ошибка загрузки настроек: {e}")
            
    def _save_settings(self) -> None:
        """Сохраняет настройки в файл"""
        try:
            with open(os.path.join(SAVES_DIR, "settings.json"), "w") as f:
                json.dump(self.settings, f, indent=4)
        except Exception as e:
            print(f"Ошибка сохранения настроек: {e}")
            
    def _create_buttons(self) -> None:
        """Создает кнопки для интерфейса"""
        # Кнопки меню
        btn_width, btn_height = 300, 60
        center_x = SCREEN_WIDTH // 2 - btn_width // 2
        
        self.menu_buttons = [
            Button(center_x, 250, btn_width, btn_height, "Играть", COLORS["GREEN"], COLORS["LIGHT_BLUE"]),
            Button(center_x, 330, btn_width, btn_height, "Коллекция", COLORS["BLUE"], COLORS["LIGHT_BLUE"]),
            Button(center_x, 410, btn_width, btn_height, "Настройки", COLORS["YELLOW"], COLORS["LIGHT_BLUE"]),
            Button(center_x, 490, btn_width, btn_height, "Выход", COLORS["RED"], COLORS["LIGHT_BLUE"])
        ]
        
        # Кнопки настроек
        self.settings_buttons = [
            Button(100, 200, 200, 50, "Громкость музыки -", COLORS["BLUE"], COLORS["LIGHT_BLUE"]),
            Button(350, 200, 200, 50, "Громкость музыки +", COLORS["BLUE"], COLORS["LIGHT_BLUE"]),
            Button(100, 280, 200, 50, "Громкость звуков -", COLORS["GREEN"], COLORS["LIGHT_BLUE"]),
            Button(350, 280, 200, 50, "Громкость звуков +", COLORS["GREEN"], COLORS["LIGHT_BLUE"]),
            Button(100, 360, 200, 50, "Легкая сложность", COLORS["YELLOW"], COLORS["LIGHT_BLUE"]),
            Button(350, 360, 200, 50, "Сложная сложность", COLORS["RED"], COLORS["LIGHT_BLUE"]),
            Button(SCREEN_WIDTH // 2 - 100, 500, 200, 50, "Назад", COLORS["GRAY"], COLORS["LIGHT_BLUE"])
        ]
        
        # Кнопки игрового процесса
        self.game_buttons = [
            Button(800, 400, 150, 50, "Обменять", COLORS["BLUE"], COLORS["LIGHT_BLUE"]),
            Button(800, 480, 150, 50, "Сдаться", COLORS["RED"], COLORS["LIGHT_BLUE"]),
            Button(800, 560, 150, 50, "Меню", COLORS["GRAY"], COLORS["LIGHT_BLUE"])
        ]
        
        # Кнопки конца игры
        self.game_over_buttons = [
            Button(SCREEN_WIDTH // 2 - 150, 400, 300, 60, "Играть снова", COLORS["GREEN"], COLORS["LIGHT_BLUE"]),
            Button(SCREEN_WIDTH // 2 - 150, 480, 300, 60, "В меню", COLORS["GRAY"], COLORS["LIGHT_BLUE"])
        ]
        
    def _create_cards(self) -> List[Card]:
        """Создает все карты для игры"""
        cards_data = [
            {"id": "golem", "name": "Голем", "damage": 7, "health": 100, "rarity": "rare"},
            {"id": "zombie", "name": "Зомби", "damage": 4, "health": 20, "rarity": "common"},
            {"id": "creeper", "name": "Крипер", "damage": 9, "health": 20, "rarity": "common"},
            {"id": "skeleton", "name": "Скелет", "damage": 4, "health": 20, "rarity": "common"},
            {"id": "spider", "name": "Паук", "damage": 2, "health": 15, "rarity": "common"},
            {"id": "wither", "name": "Визер", "damage": 30, "health": 150, "rarity": "epic"},
            {"id": "enderman", "name": "Эндермен", "damage": 7, "health": 40, "rarity": "rare"},
            {"id": "herobrine", "name": "Херобрин", "damage": 50, "health": 200, "rarity": "legendary"}
        ]
        
        cards = []
        for data in cards_data:
            image_path = os.path.join(IMAGES_DIR, f"{data['id']}.png")
            card = Card(
                data["id"],
                data["name"],
                data["damage"],
                data["health"],
                image_path,
                data["rarity"]
            )
            cards.append(card)
        return cards
        
    def _initialize_deck(self):
        """Инициализация колоды"""
        # Создаем копии карт для колоды
        self.deck = []
        for card in self.all_cards:
            # Добавляем по 2 копии каждой карты
            self.deck.append(card)
            self.deck.append(card)
        random.shuffle(self.deck)
        
        # Создаем колоду обмена (может быть отдельная)
        self.exchange_deck = self.deck.copy()
        random.shuffle(self.exchange_deck)
        
    def _deal_cards(self):
        """Раздает карты игрокам"""
        # Очищаем руки игроков
        self.player.hand = []
        self.bot.hand = []
        # Раздаем по 3 карты каждому
        for _ in range(3):
            if self.deck:
                card_player = self.deck.pop()
                self.player.hand.append(card_player)
                # Анимация перемещения карты
                self.animation_manager.add_animation(
                    CardMoveAnimation(
                        card_player,
                        (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
                        (50 + len(self.player.hand) * 180, 400),
                        0.5
                    )
                )
            if self.deck:
                card_bot = self.deck.pop()
                self.bot.hand.append(card_bot)
                self.animation_manager.add_animation(
                    CardMoveAnimation(
                        card_bot,
                        (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
                        (50 + len(self.bot.hand) * 180, 100),
                        0.5
                    )
                )
                
    def _resolve_battle(self):
        """Обработка боя между выбранными картами"""
        if not (self.player.selected_card and self.bot.selected_card):
            return
        # Анимация атаки
        self.animation_manager.add_animation(
            CardAttackAnimation(self.player.selected_card, self.bot.selected_card)
        )
        # Ждем завершения анимации
        while self.animation_manager.is_animating():
            self._handle_events()
            self._draw_game()
            pygame.display.flip()
            self.clock.tick(FPS)
        # Определение победителя
        player_wins = self.player.selected_card.can_beat(self.bot.selected_card)
        bot_wins = self.bot.selected_card.can_beat(self.player.selected_card)
        # Наносим урон
        if player_wins and not bot_wins:
            self.bot.take_damage(self.player.selected_card.damage)
            self.sounds["card_attack"].play()
        elif bot_wins and not player_wins:
            self.player.take_damage(self.bot.selected_card.damage)
            self.sounds["card_attack"].play()
        # Удаляем мертвые карты
        if not self.player.selected_card.is_alive():
            self.player.hand.remove(self.player.selected_card)
        if not self.bot.selected_card.is_alive():
            self.bot.hand.remove(self.bot.selected_card)
        # Сброс выбора
        self.player.deselect_card()
        self.bot.deselect_card()
        # Проверка конца игры
        if not self.player.is_alive() or not self.bot.is_alive():
            self._handle_game_over()
            
    def _handle_game_over(self):
        """Обработка окончания игры"""
        winner = "Игрок" if self.player.is_alive() else "Бот"
        self.winner_text = f"{winner} победил!"
        if winner == "Игрок":
            self.sounds["victory"].play()
            # Добавляем случайную карту в коллекцию
            if self.deck:
                new_card = random.choice(self.deck)
                self.player.add_to_collection(new_card)
        else:
            self.sounds["defeat"].play()
        self.state = GameState.GAME_OVER
        
    def _draw_menu(self):
        """Отрисовка меню"""
        self.screen.blit(self.background, (0, 0))
        title = self.font_large.render("Mine Card Game", True, COLORS["YELLOW"])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 150))
        self.screen.blit(title, title_rect)
        for button in self.menu_buttons:
            button.draw(self.screen)
            
    def _draw_settings(self):
        """Отрисовка настроек"""
        self.screen.fill(COLORS["DARK_GRAY"])
        title = self.font_large.render("Настройки", True, COLORS["WHITE"])
        title_rect = title.get_rect(center=(SCREEN_WIDTH // 2, 100))
        self.screen.blit(title, title_rect)
        # Текущие значения настроек
        music_vol = self.font_medium.render(f"Громкость музыки: {int(self.settings['music_volume'] * 100)}%", True, COLORS["WHITE"])
        sound_vol = self.font_medium.render(f"Громкость звуков: {int(self.settings['sound_volume'] * 100)}%", True, COLORS["WHITE"])
        difficulty = self.font_medium.render(f"Сложность: {self.settings['difficulty']}", True, COLORS["WHITE"])
        self.screen.blit(music_vol, (100, 150))
        self.screen.blit(sound_vol, (100, 230))
        self.screen.blit(difficulty, (100, 310))
        for button in self.settings_buttons:
            button.draw(self.screen)
            
    def _draw_game(self):
        """Отрисовка игрового поля"""
        self.screen.blit(self.background, (0, 0))
        # Рука бота (скрыта)
        self.bot.draw_hand(self.screen, 50, 100, show_cards=False)
        # Если бот выбрал карту, показываем ее
        if self.bot.selected_card and self.bot.selected_card in self.bot.hand:
            index = self.bot.hand.index(self.bot.selected_card)
            self.bot.selected_card.draw(self.screen, 50 + index * 180, 100)
        # Рука игрока
        self.player.draw_hand(self.screen, 50, 400)
        # Информация о здоровье
        player_health_text = self.font_medium.render(f"{self.player.name}: {self.player.health}/{self.player.max_health}", True, COLORS["WHITE"])
        self.screen.blit(player_health_text, (50, 370))
        bot_health_text = self.font_medium.render(f"{self.bot.name}: {self.bot.health}/{self.bot.max_health}", True, COLORS["WHITE"])
        self.screen.blit(bot_health_text, (50, 70))
        # Информация о выбранных картах
        if self.player.selected_card:
            self.player.selected_card.draw(self.screen, 800, 400)
        if self.bot.selected_card:
            self.bot.selected_card.draw(self.screen, 800, 100)
        # Кнопки игрового процесса
        for button in self.game_buttons:
            button.draw(self.screen)
        # Анимации
        self.animation_manager.draw(self.screen)
        
    def _draw_game_over(self):
        """Отрисовка экрана окончания игры"""
        self.screen.fill(COLORS["DARK_GRAY"])
        text = self.font_large.render(self.winner_text, True, COLORS["YELLOW"])
        rect = text.get_rect(center=(SCREEN_WIDTH // 2, 200))
        self.screen.blit(text, rect)
        for button in self.game_over_buttons:
            button.draw(self.screen)
            
    def _handle_events(self):
        """Обработка событий"""
        for event in pygame.event.get():
            if event.type == QUIT:
                self.running = False
            elif event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    self.running = False
            elif event.type == MOUSEMOTION:
                pos = event.pos
                self._update_hover(pos)
            elif event.type == MOUSEBUTTONDOWN:
                pos = event.pos
                self._handle_click(event)
                
    def _update_hover(self, pos):
        """Обновление состояния hover для кнопок"""
        if self.state == GameState.MENU:
            for btn in self.menu_buttons:
                btn.check_hover(pos)
        elif self.state == GameState.SETTINGS:
            for btn in self.settings_buttons:
                btn.check_hover(pos)
        elif self.state == GameState.GAME:
            for btn in self.game_buttons:
                btn.check_hover(pos)
        elif self.state == GameState.GAME_OVER:
            for btn in self.game_over_buttons:
                btn.check_hover(pos)
        elif self.state == GameState.COLLECTION:
            pass  # Можно добавить, если нужно
            
    def _handle_click(self, event: pygame.event.Event):
        """Обработка кликов по кнопкам"""
        if self.state == GameState.MENU:
            for btn in self.menu_buttons:
                if btn.is_clicked(event):
                    if btn.text == "Играть":
                        self._start_game()
                    elif btn.text == "Коллекция":
                        self._open_collection()
                    elif btn.text == "Настройки":
                        self.state = GameState.SETTINGS
                    elif btn.text == "Выход":
                        self.running = False
        elif self.state == GameState.SETTINGS:
            for btn in self.settings_buttons:
                if btn.is_clicked(event):
                    self._handle_settings_button(btn)
            # Кнопка назад
            back_button = self.settings_buttons[-1]
            if back_button.is_clicked(event):
                self._save_settings()
                self.state = GameState.MENU
        elif self.state == GameState.GAME:
            for btn in self.game_buttons:
                if btn.is_clicked(event):
                    if btn.text == "Обменять":
                        self._exchange_cards()
                    elif btn.text == "Сдаться":
                        self._player_surrender()
                    elif btn.text == "Меню":
                        self._return_to_menu()
            # Обработка выбора карт
            self._handle_card_selection(event)
        elif self.state == GameState.GAME_OVER:
            for btn in self.game_over_buttons:
                if btn.is_clicked(event):
                    if btn.text == "Играть снова":
                        self._start_game()
                    elif btn.text == "В меню":
                        self.state = GameState.MENU
        elif self.state == GameState.COLLECTION:
            # Обработка нажатия на коллекцию
            mouse_pos = event.pos
            for i, card in enumerate(self.player.collection):
                x = 50 + (i % 6) * 160
                y = 100 + (i // 6) * 200
                rect = pygame.Rect(x, y, 150, 150)
                if rect.collidepoint(mouse_pos):
                    # Можно реализовать просмотр или удаление
                    pass
            # Кнопка назад
            back_button = Button(SCREEN_WIDTH - 150, SCREEN_HEIGHT - 80, 120, 50, "Назад", COLORS["GRAY"], COLORS["LIGHT_BLUE"])
            if back_button.rect.collidepoint(event.pos):
                self.state = GameState.MENU
                
    def _handle_settings_button(self, btn):
        """Обработка кнопок настроек"""
        if "музыка -" in btn.text:
            self.settings["music_volume"] = max(0.0, self.settings["music_volume"] - 0.1)
            pygame.mixer.music.set_volume(self.settings["music_volume"])
        elif "музыка +" in btn.text:
            self.settings["music_volume"] = min(1.0, self.settings["music_volume"] + 0.1)
            pygame.mixer.music.set_volume(self.settings["music_volume"])
        elif "звуков -" in btn.text:
            self.settings["sound_volume"] = max(0.0, self.settings["sound_volume"] - 0.1)
            for sound in self.sounds.values():
                sound.set_volume(self.settings["sound_volume"])
        elif "звуков +" in btn.text:
            self.settings["sound_volume"] = min(1.0, self.settings["sound_volume"] + 0.1)
            for sound in self.sounds.values():
                sound.set_volume(self.settings["sound_volume"])
        elif "Легкая" in btn.text:
            self.settings["difficulty"] = "easy"
            self.bot.difficulty = "easy"
        elif "Сложная" in btn.text:
            self.settings["difficulty"] = "hard"
            self.bot.difficulty = "hard"
            
    def _start_game(self):
        """Запуск новой игры"""
        self._initialize_deck()
        self._deal_cards()
        self.player.health = self.player.max_health
        self.bot.health = self.bot.max_health
        self.player.hand.clear()
        self.bot.hand.clear()
        self.state = GameState.GAME
        
    def _open_collection(self):
        """Открытие коллекции карт"""
        self.state = GameState.COLLECTION
        
    def _return_to_menu(self):
        """Возврат в главное меню"""
        self.state = GameState.MENU
        
    def _exchange_cards(self):
        """Обмен карт"""
        # Простая логика обмена: заменяем случайную карту из руки
        if self.player.hand:
            card_to_replace = random.choice(self.player.hand)
            self.player.hand.remove(card_to_replace)
            if self.exchange_deck:
                new_card = self.exchange_deck.pop()
                self.player.hand.append(new_card)
                # Анимация обмена
                self.animation_manager.add_animation(
                    CardMoveAnimation(
                        new_card,
                        (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
                        (50 + len(self.player.hand) * 180, 400),
                        0.5
                    )
                )
        # Аналогично для бота
        if self.bot.hand:
            card_to_replace = random.choice(self.bot.hand)
            self.bot.hand.remove(card_to_replace)
            if self.exchange_deck:
                new_card = self.exchange_deck.pop()
                self.bot.hand.append(new_card)
                self.animation_manager.add_animation(
                    CardMoveAnimation(
                        new_card,
                        (SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2),
                        (50 + len(self.bot.hand) * 180, 100),
                        0.5
                    )
                )
                
    def _player_surrender(self):
        """Объявление сдачи"""
        self._handle_game_over()
        
    def _handle_card_selection(self, event: pygame.event.Event):
        """Обработка выбора карты игроком"""
        if event.type != MOUSEBUTTONDOWN:
            return
        pos = event.pos
        for card in self.player.hand:
            index = self.player.hand.index(card)
            x = 50 + index * 180
            y = 400
            rect = pygame.Rect(x, y, 150, 150)
            if rect.collidepoint(pos):
                self.player.select_card(card)
                # После выбора карты, бот выбирает свою
                self.bot.choose_card(self.player.selected_card)
                # После выбора обеих карт, можно начать бой
                if self.player.selected_card and self.bot.selected_card:
                    self._resolve_battle()
                break
                
    def run(self):
        """Главный цикл игры"""
        while self.running:
            self._handle_events()
            if self.state == GameState.MENU:
                self._draw_menu()
            elif self.state == GameState.SETTINGS:
                self._draw_settings()
            elif self.state == GameState.GAME:
                self._draw_game()
            elif self.state == GameState.GAME_OVER:
                self._draw_game_over()
            elif self.state == GameState.COLLECTION:
                self._draw_collection()
            pygame.display.flip()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()
        
    def _draw_collection(self):
        """Отрисовка коллекции карт"""
        self.screen.fill(COLORS["DARK_GRAY"])
        title = self.font_large.render("Коллекция карт", True, COLORS["YELLOW"])
        rect = title.get_rect(center=(SCREEN_WIDTH // 2, 50))
        self.screen.blit(title, rect)
        # Отрисовка карт коллекции
        for i, card in enumerate(self.player.collection):
            x = 50 + (i % 6) * 160
            y = 100 + (i // 6) * 200
            card.draw(self.screen, x, y)
        # Кнопка назад
        back_button = Button(SCREEN_WIDTH - 150, SCREEN_HEIGHT - 80, 120, 50, "Назад", COLORS["GRAY"], COLORS["LIGHT_BLUE"])
        back_button.draw(self.screen)
        # Обработка нажатия
        mouse_pos = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == MOUSEBUTTONDOWN:
                if back_button.rect.collidepoint(mouse_pos):
                    self.state = GameState.MENU

# Запуск игры
if __name__ == "__main__":
    game = Game()
    game.run()
