import pygame
import sys
import math

pygame.init()

# ---------- CONFIG ----------

WIDTH, HEIGHT = 4480, 2520
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT), pygame.FULLSCREEN)
pygame.display.set_caption("Buttery Smooth 3D Universe")

FPS = 60

# Two alternating space colors (BLUE ↔ YELLOW)
SPACE_BLUE  = (20, 60, 150)
SPACE_YELLOW = (255, 240, 80)

frame_toggle = 0  # switches every frame

# Depth settings
MAX_Z = 500.0
MIN_Z = 0.1

# Motion smoothing
POSITION_SMOOTHING = 0.15
VELOCITY_SMOOTHING = 0.25
CAMERA_SMOOTHING = 0.08


# ---------- ENGINE CLASSES ----------

class DepthObject:
    """3D object with buttery smooth motion."""

    def __init__(self, x, y, z, base_radius, color, glow=False, is_player=False):
        self.x = x
        self.y = y
        self.z = z

        self.target_x = x
        self.target_y = y
        self.target_z = z

        self.vx = 0
        self.vy = 0
        self.vz = 0

        self.base_radius = base_radius
        self.color = color
        self.glow = glow
        self.is_player = is_player

    def clamp_depth(self):
        self.target_z = max(MIN_Z, min(MAX_Z, self.target_z))

    def smooth_update(self, dt):
        self.x += (self.target_x - self.x) * POSITION_SMOOTHING
        self.y += (self.target_y - self.y) * POSITION_SMOOTHING
        self.z += (self.target_z - self.z) * POSITION_SMOOTHING

        self.vx *= 0.92
        self.vy *= 0.92
        self.vz *= 0.92


class DepthUniverse:
    """3D space with buttery smooth motion."""

    def __init__(self, width, height):
        self.width = width
        self.height = height
        self.objects = []

        self.cam_x = 0
        self.cam_y = 0
        self.cam_z = 50.0

        self.cam_x_smooth = 0
        self.cam_y_smooth = 0
        self.cam_z_smooth = 50.0

        # Box boundaries
        self.floor_y = 300
        self.ceiling_y = -300
        self.left_wall_x = -500
        self.right_wall_x = 500
        self.back_wall_z = MAX_Z - 10
        self.front_wall_z = 1
        self.box_depth = MAX_Z

    def add_object(self, obj):
        self.objects.append(obj)

    def update(self, dt, keys):
        cam_speed = 300 * dt
        cam_z_speed = 60 * dt

        if keys[pygame.K_a]: self.cam_x -= cam_speed
        if keys[pygame.K_d]: self.cam_x += cam_speed
        if keys[pygame.K_w]: self.cam_y -= cam_speed
        if keys[pygame.K_s]: self.cam_y += cam_speed
        if keys[pygame.K_q]: self.cam_z += cam_z_speed
        if keys[pygame.K_e]: self.cam_z -= cam_z_speed

        self.cam_z = max(MIN_Z, min(MAX_Z, self.cam_z))

        self.cam_x_smooth += (self.cam_x - self.cam_x_smooth) * CAMERA_SMOOTHING
        self.cam_y_smooth += (self.cam_y - self.cam_y_smooth) * CAMERA_SMOOTHING
        self.cam_z_smooth += (self.cam_z - self.cam_z_smooth) * CAMERA_SMOOTHING

        player_speed = 400 * dt
        player_z_speed = 80 * dt

        for obj in self.objects:
            if not obj.is_player:
                continue

            if keys[pygame.K_LEFT]: obj.target_x -= player_speed
            if keys[pygame.K_RIGHT]: obj.target_x += player_speed
            if keys[pygame.K_UP]: obj.target_y -= player_speed
            if keys[pygame.K_DOWN]: obj.target_y += player_speed
            if keys[pygame.K_z]: obj.target_z += player_z_speed
            if keys[pygame.K_x]: obj.target_z -= player_z_speed

            obj.clamp_depth()
            obj.smooth_update(dt)

            self._apply_collision(obj)

    def render(self, surface):
        '''# ----------- SPACE COLOR FLOOD HERE -----------
        global frame_toggle
        if frame_toggle % 2 == 0:
            surface.fill(SPACE_BLUE)
        else:
            surface.fill(SPACE_YELLOW)
        frame_toggle += 1
        '''

        surface.fill((0, 0, 0))  # black space

        # ------------------------------------------------

        # Draw box + player normally
        self._draw_box(surface)
        for obj in self.objects:
            if obj.is_player:
                self._draw_depth_object(surface, obj)
                break

    # ---------- BOX WALLS (unchanged) ----------

    def _draw_box(self, surface):
        self._draw_solid_plane(surface, self.floor_y,   (20,60,150), True)
        self._draw_solid_plane(surface, self.ceiling_y, (200,180,50), False)
        self._draw_side_wall(surface, self.left_wall_x,  (150,30,30), True)
        self._draw_side_wall(surface, self.right_wall_x, (30,150,30), False)

    def _draw_solid_plane(self, surface, world_y, color, is_floor):
        points = []
        for x in [-2000, 2000]:
            z = 0
            scale = self._perspective_scale(z)
            screen_x = (x - self.cam_x_smooth) * scale + self.width/2
            screen_y = (world_y - self.cam_y_smooth) * scale + self.height/2
            points.append((screen_x, screen_y))

        for x in [2000, -2000]:
            z = self.box_depth
            scale = self._perspective_scale(z)
            screen_x = (x - self.cam_x_smooth) * scale + self.width/2
            screen_y = (world_y - self.cam_y_smooth) * scale + self.height/2
            points.append((screen_x, screen_y))

        if len(points) == 4:
            pygame.draw.polygon(surface, color, points)

    def _draw_side_wall(self, surface, world_x, color, is_left):
        points = []

        # bottom-near
        z = 0
        scale = self._perspective_scale(z)
        screen_x = (world_x - self.cam_x_smooth)*scale + self.width/2
        screen_y = (self.floor_y - self.cam_y_smooth)*scale + self.height/2
        points.append((screen_x, screen_y))

        # bottom-far
        z = self.box_depth
        scale = self._perspective_scale(z)
        screen_x = (world_x - self.cam_x_smooth)*scale + self.width/2
        screen_y = (self.floor_y - self.cam_y_smooth)*scale + self.height/2
        points.append((screen_x, screen_y))

        # top-far
        screen_y = (self.ceiling_y - self.cam_y_smooth)*scale + self.height/2
        points.append((screen_x, screen_y))

        # top-near
        z = 0
        scale = self._perspective_scale(z)
        screen_x = (world_x - self.cam_x_smooth)*scale + self.width/2
        screen_y = (self.ceiling_y - self.cam_y_smooth)*scale + self.height/2
        points.append((screen_x, screen_y))

        pygame.draw.polygon(surface, color, points)

    # ---------- OBJECT + DEPTH ----------

    def _perspective_scale(self, z):
        fov = 300
        return fov / max(z*2, 0.1)

    def _apply_collision(self, obj):
        scale = self._perspective_scale(obj.z)
        radius = obj.base_radius * scale

        if obj.y + radius > self.floor_y:
            obj.y = self.floor_y - radius
            obj.target_y = obj.y

        if obj.y - radius < self.ceiling_y:
            obj.y = self.ceiling_y + radius
            obj.target_y = obj.y

        if obj.x - radius < self.left_wall_x:
            obj.x = self.left_wall_x + radius
            obj.target_x = obj.x

        if obj.x + radius > self.right_wall_x:
            obj.x = self.right_wall_x - radius
            obj.target_x = obj.x

    def _draw_depth_object(self, surface, obj):
        scale = self._perspective_scale(obj.z)
        radius = max(1, int(obj.base_radius * scale))

        screen_x = (obj.x - self.cam_x_smooth)*scale + self.width/2
        screen_y = (obj.y - self.cam_y_smooth)*scale + self.height/2

        pygame.draw.circle(surface, obj.color, (int(screen_x), int(screen_y)), radius)



# ---------- UNIVERSE SETUP ----------

def create_universe():
    uni = DepthUniverse(WIDTH, HEIGHT)
    player = DepthObject(0,0,30,40,(100,200,255),glow=False,is_player=True)
    uni.add_object(player)
    return uni


# ---------- MAIN LOOP ----------

def main():
    clock = pygame.time.Clock()
    universe = create_universe()

    running = True
    while running:
        dt = clock.tick(FPS)/1000

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        keys = pygame.key.get_pressed()
        universe.update(dt, keys)
        universe.render(SCREEN)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
