"""
breakout.py - Classic Breakout for SCS
"""
from scs import *

try:
    from extensions.proc_audio_extension import get_audio_engine
    HAS_PROC_AUDIO = True
except Exception as e:
    print(f"[breakout] proc_audio import failed: {e}")
    HAS_PROC_AUDIO = False
    get_audio_engine = None


def reset_ball(app):
    app.ball_x = app.paddle_x + app.paddle_w / 2
    app.ball_y = app.paddle_y - app.ball_r - 3
    app.ball_vx = 4.2
    app.ball_vy = -5.6
    app.ball_attached = True


def reset_game(app):
    app.paddle_w = 150
    app.paddle_h = 18
    app.paddle_x = (app.width - app.paddle_w) / 2
    app.paddle_y = 630
    app.paddle_speed = 9

    app.ball_r = 9
    app.lives = 3
    app.score = 0
    app.state = "playing"
    app.bricks = []

    cols = 10
    rows = 6
    gap = 8
    left = 55
    top = 70
    brick_w = (app.width - 2 * left - (cols - 1) * gap) / cols
    brick_h = 34
    colors = [
        rgb(235, 82, 82),
        rgb(235, 145, 62),
        rgb(238, 205, 74),
        rgb(85, 190, 125),
        rgb(78, 155, 225),
        rgb(170, 110, 210),
    ]
    for row in range(rows):
        for col in range(cols):
            app.bricks.append({
                "x": left + col * (brick_w + gap),
                "y": top + row * (brick_h + gap),
                "w": brick_w,
                "h": brick_h,
                "color": colors[row],
                "alive": True,
            })

    reset_ball(app)


def play_sound(app, preset, event_id):
    if not HAS_PROC_AUDIO or app.audio is None:
        return
    try:
        app.audio.play(preset, seed=event_id)
    except Exception as e:
        app.labErrors = f"audio: {e}"


def onAppStart(app):
    def _debug(msg):
        try:
            window.console.log(msg)
            return
        except Exception:
            print(msg)

    _debug("[breakout] onAppStart enter")
    app.width = 1050
    app.height = 700
    app.background = rgb(12, 18, 36)
    app.stepsPerSecond = 60
    app.labErrors = ""
    app.labStatus = "Move with A and D"

    app.audio = None
    if HAS_PROC_AUDIO:
        try:
            app.audio = get_audio_engine()
        except Exception as e:
            app.labErrors = f"audio init: {e}"

    reset_game(app)
    _debug("[breakout] onAppStart done")


def onKeyPress(app, key):
    if app.audio is not None:
        try:
            app.audio.resume()
        except Exception:
            pass

    low = str(key).lower() if key is not None else ""
    if low == " ":
        if app.state in ("gameover", "won"):
            reset_game(app)
        elif app.ball_attached:
            app.ball_attached = False
            app.ball_vx = 4.2
            app.ball_vy = -5.6
    elif low == "r":
        reset_game(app)


def onKeyHold(app, keys):
    if app.state != "playing":
        return
    moving_left = "a" in keys or "A" in keys
    moving_right = "d" in keys or "D" in keys
    if moving_left:
        app.paddle_x -= app.paddle_speed
    if moving_right:
        app.paddle_x += app.paddle_speed
    app.paddle_x = max(20, min(app.width - app.paddle_w - 20, app.paddle_x))
    if app.ball_attached:
        app.ball_x = app.paddle_x + app.paddle_w / 2


def lose_life(app):
    app.lives -= 1
    play_sound(app, "character.footstep_grass", 17)
    if app.lives <= 0:
        app.state = "gameover"
        app.labStatus = "Game over. Press Space or R to restart."
    else:
        reset_ball(app)
        app.labStatus = f"{app.lives} lives remaining"


def ball_hits_rect(app, brick):
    closest_x = max(brick["x"], min(app.ball_x, brick["x"] + brick["w"]))
    closest_y = max(brick["y"], min(app.ball_y, brick["y"] + brick["h"]))
    dx = app.ball_x - closest_x
    dy = app.ball_y - closest_y
    return dx * dx + dy * dy <= app.ball_r * app.ball_r


def onStep(app):
    if app.state != "playing":
        return

    if app.ball_attached:
        app.ball_x = app.paddle_x + app.paddle_w / 2
        app.ball_y = app.paddle_y - app.ball_r - 3
        return

    app.ball_x += app.ball_vx
    app.ball_y += app.ball_vy

    if app.ball_x - app.ball_r <= 0:
        app.ball_x = app.ball_r
        app.ball_vx = abs(app.ball_vx)
        play_sound(app, "weapon.laser_01", 21)
    elif app.ball_x + app.ball_r >= app.width:
        app.ball_x = app.width - app.ball_r
        app.ball_vx = -abs(app.ball_vx)
        play_sound(app, "weapon.laser_01", 22)

    if app.ball_y - app.ball_r <= 0:
        app.ball_y = app.ball_r
        app.ball_vy = abs(app.ball_vy)
        play_sound(app, "weapon.laser_01", 23)

    if app.ball_y - app.ball_r > app.height:
        lose_life(app)
        return

    paddle_left = app.paddle_x
    paddle_right = app.paddle_x + app.paddle_w
    paddle_top = app.paddle_y
    if (app.ball_vy > 0 and
        app.ball_y + app.ball_r >= paddle_top and
        app.ball_y - app.ball_r <= paddle_top + app.paddle_h and
        app.ball_x >= paddle_left and app.ball_x <= paddle_right):
        app.ball_y = paddle_top - app.ball_r
        relative = (app.ball_x - (paddle_left + app.paddle_w / 2)) / (app.paddle_w / 2)
        speed = min(8.5, (app.ball_vx * app.ball_vx + app.ball_vy * app.ball_vy) ** 0.5)
        app.ball_vx = relative * 7.0
        app.ball_vy = -max(5.0, speed)
        play_sound(app, "character.jump", 31)

    for brick in app.bricks:
        if brick["alive"] and ball_hits_rect(app, brick):
            brick["alive"] = False
            app.score += 100
            app.labStatus = f"Score: {app.score}"

            overlap_left = app.ball_x + app.ball_r - brick["x"]
            overlap_right = brick["x"] + brick["w"] - (app.ball_x - app.ball_r)
            overlap_top = app.ball_y + app.ball_r - brick["y"]
            overlap_bottom = brick["y"] + brick["h"] - (app.ball_y - app.ball_r)
            minimum = min(overlap_left, overlap_right, overlap_top, overlap_bottom)
            if minimum == overlap_left or minimum == overlap_right:
                app.ball_vx = -app.ball_vx
            else:
                app.ball_vy = -app.ball_vy
            play_sound(app, "ui.coin_pickup", 40 + app.score)

            if not any(item["alive"] for item in app.bricks):
                app.state = "won"
                app.labStatus = "You win! Press Space or R to play again."
                play_sound(app, "weapon.explosion_large", 50)
            break


def redrawAll(app):
    drawRect(0, 0, app.width, app.height, fill=app.background)

    drawLabel("BREAKOUT", app.width / 2, 28, size=32, bold=True, fill=rgb(235, 235, 245))
    drawLabel(f"Score: {app.score}", 55, 28, size=20, fill=rgb(180, 210, 255), align="left")
    drawLabel(f"Lives: {app.lives}", app.width - 55, 28, size=20, fill=rgb(180, 210, 255), align="right")

    for brick in app.bricks:
        if brick["alive"]:
            drawRect(brick["x"], brick["y"], brick["w"], brick["h"],
                     fill=brick["color"], border=rgb(250, 250, 250),
                     borderWidth=1)

    drawRect(app.paddle_x, app.paddle_y, app.paddle_w, app.paddle_h,
             fill=rgb(90, 205, 230), border=rgb(220, 250, 255),
             borderWidth=2, roundness=8)
    drawCircle(app.ball_x, app.ball_y, app.ball_r,
               fill=rgb(255, 245, 210), border=rgb(255, 255, 255),
               borderWidth=2)

    if app.ball_attached and app.state == "playing":
        drawLabel("Press Space to launch", app.width / 2, 680,
                  size=18, fill=rgb(210, 220, 240))

    if app.state == "gameover":
        drawRect(300, 300, 450, 110, fill=rgb(25, 30, 55),
                 border=rgb(235, 82, 82), borderWidth=3, roundness=12)
        drawLabel("GAME OVER", app.width / 2, 335, size=38,
                  bold=True, fill=rgb(255, 120, 120))
        drawLabel("Press Space or R to restart", app.width / 2, 382,
                  size=20, fill=rgb(235, 235, 245))
    elif app.state == "won":
        drawRect(300, 300, 450, 110, fill=rgb(25, 45, 55),
                 border=rgb(100, 225, 160), borderWidth=3, roundness=12)
        drawLabel("YOU WIN", app.width / 2, 335, size=38,
                  bold=True, fill=rgb(120, 240, 180))
        drawLabel("Press Space or R to play again", app.width / 2, 382,
                  size=20, fill=rgb(235, 235, 245))

    if app.labErrors:
        drawLabel(app.labErrors, app.width / 2, 665, size=16,
                  fill=rgb(255, 120, 120))
    else:
        drawLabel(app.labStatus, app.width / 2, 655, size=14,
                  fill=rgb(150, 170, 205))


def main():
    runApp(1050, 700)


main()
