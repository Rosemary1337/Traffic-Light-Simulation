import tkinter as tk
import random, time, threading

CLR_BG = "#000000"
CLR_ROAD = "#494949"
CLR_CAR = ["#AEAEAE", "#3498db", "#2ecc71", "#f1c40f", "#9b59b6"]

GREEN_PHASE, YELLOW_PHASE, RED_PHASE = 10, 2, 12
LANE_WIDTH, INTERP_STEPS = 120, 20

class TrafficLightGUI:
    def __init__(self, root):
        self.root = root
        root.title("Lampu Lalu Lintas")
        root.configure(bg=CLR_BG)
        
        self.canvas_w = self.canvas_h = 700
        self.center_x = self.center_y = self.canvas_w // 2
        self.fixed_speed = 5.0
        self.running = True

        self.canvas = tk.Canvas(root, width=self.canvas_w, height=self.canvas_h, bg="#1e1e1e", highlightthickness=0)
        self.canvas.pack()
        self.draw_road()

        offset = 80
        self.light_pos = {
            "Utara": (self.center_x, offset),
            "Timur": (self.canvas_w - offset, self.center_y),
            "Selatan": (self.center_x, self.canvas_h - offset),
            "Barat": (offset, self.center_y)
        }

        self.lights = {
            d: {
                "circle": self.canvas.create_oval(x-25, y-25, x+25, y+25, fill="black"),
                "label": self.canvas.create_text(x, y+35, text=d, fill="white", font=("Arial", 10))
            } for d, (x, y) in self.light_pos.items()
        }

        self.dirs = ["Utara", "Timur", "Selatan", "Barat"]
        self.current_green, self.sequence_index = "Utara", 0
        self.cars = []
        self.spawn_timer = time.monotonic()
        self.next_light_change = time.monotonic() + GREEN_PHASE
        self.reset_lights()

        threading.Thread(target=self.loop, daemon=True).start()

    def draw_road(self):
        r = 120
        cx, cy = self.center_x, self.center_y
        self.canvas.create_rectangle(0, cy - r, self.canvas_w, cy + r, fill=CLR_ROAD, outline="")
        self.canvas.create_rectangle(cx - r, 0, cx + r, self.canvas_h, fill=CLR_ROAD, outline="")
        for line in [(0, cy, cx - r, cy), (cx + r, cy, self.canvas_w, cy),
                     (cx, 0, cx, cy - r), (cx, cy + r, cx, self.canvas_h)]:
            self.canvas.create_line(*line, fill="white", width=2)

    def reset_lights(self):
        self.lights_state = {d: {"color": "green" if d == self.current_green else "red"} for d in self.dirs}
        self.update_lights_display()

    def update_lights_display(self):
        for d, data in self.lights_state.items():
            self.canvas.itemconfig(self.lights[d]["circle"], fill=data["color"])

    def update_lights(self):
        now = time.monotonic()
        if now < self.next_light_change: return
        cur_color = self.lights_state[self.current_green]["color"]
        if cur_color == "green":
            self.lights_state[self.current_green]["color"] = "yellow"
            self.next_light_change = now + YELLOW_PHASE
        elif cur_color == "yellow":
            self.lights_state[self.current_green]["color"] = "red"
            self.sequence_index = (self.sequence_index + 1) % len(self.dirs)
            self.current_green = self.dirs[self.sequence_index]
            self.lights_state[self.current_green]["color"] = "green"
            self.next_light_change = now + GREEN_PHASE
        self.update_lights_display()

    def get_turn_vector(self, tgt):
        return {"Utara": (0, 1), "Timur": (-1, 0), "Selatan": (0, -1), "Barat": (1, 0)}[tgt]

    def spawn_car(self):
        now = time.monotonic()
        if now - self.spawn_timer < 1.5 or len(self.cars) >= 24: return
        self.spawn_timer = now
        src = random.choice(self.dirs)
        color = random.choice(CLR_CAR)
        speed = self.fixed_speed * random.uniform(0.8, 1.2)
        turn = random.choices(["left", "straight", "right"], weights=[0.25, 0.5, 0.25])[0]
        idx = self.dirs.index(src)
        tgt = self.dirs[(idx + (1 if turn == "left" else -1 if turn == "right" else 2)) % 4]
        lane_offset = -60 if src in ("Utara", "Timur") else 60

        pos = {
            "Utara": (self.center_x + lane_offset, -20, 0, 1),
            "Timur": (self.canvas_w + 20, self.center_y + lane_offset, -1, 0),
            "Selatan": (self.center_x + lane_offset, self.canvas_h + 20, 0, -1),
            "Barat": (-20, self.center_y + lane_offset, 1, 0)
        }
        x, y, dx, dy = pos[src]
        car = {"x": x, "y": y, "dx": dx, "dy": dy, "dir": src, "target_dir": tgt,
               "color": color, "speed": speed, "state": "straight", "step": 0}
        car["item"] = self.canvas.create_rectangle(x-15, y-15, x+15, y+15, fill=color, outline="")
        self.cars.append(car)

    def should_stop(self, car):
        if self.lights_state[car["dir"]]["color"] == "green": return False
        stop_dist = 140
        cx, cy = self.center_x, self.center_y
        dirs = {
            "Utara": (cy - stop_dist <= car["y"] <= cy - stop_dist + 20),
            "Timur": (cx + stop_dist - 40 <= car["x"] <= cx + stop_dist),
            "Selatan": (cy + stop_dist - 20 <= car["y"] <= cy + stop_dist),
            "Barat": (cx - stop_dist <= car["x"] <= cx - stop_dist + 20)
        }
        return dirs[car["dir"]]

    def car_ahead(self, car):
        for other in self.cars:
            if other is car or other["dir"] != car["dir"] or other["state"] == "turning": continue
            dx, dy = other["x"] - car["x"], other["y"] - car["y"]
            if 0 < dx * car["dx"] + dy * car["dy"] < 50: return True
        return False

    def move_cars(self):
        for car in self.cars[:]:
            if car["state"] == "turning":
                if car["step"] < INTERP_STEPS:
                    t = car["step"] / INTERP_STEPS
                    x = car["turn_start_x"] + t * (car["turn_end_x"] - car["turn_start_x"])
                    y = car["turn_start_y"] + t * (car["turn_end_y"] - car["turn_start_y"])
                    self.canvas.coords(car["item"], x-15, y-15, x+15, y+15)
                    car["step"] += 1
                    continue
                car.update({"state": "straight", "dx": car["final_dx"], "dy": car["final_dy"],
                            "x": car["turn_end_x"], "y": car["turn_end_y"]})

            if self.should_stop(car) or self.car_ahead(car): continue
            car["x"] += car["dx"] * car["speed"]
            car["y"] += car["dy"] * car["speed"]
            self.canvas.coords(car["item"], car["x"] - 15, car["y"] - 15, car["x"] + 15, car["y"] + 15)

            if car["target_dir"] != car["dir"] and car["state"] == "straight" and abs(car["x"] - self.center_x) + abs(car["y"] - self.center_y) < 20:
                car.update({"state": "turning", "step": 0, "turn_start_x": car["x"], "turn_start_y": car["y"],
                            "final_dx": self.get_turn_vector(car["target_dir"])[0],
                            "final_dy": self.get_turn_vector(car["target_dir"])[1]})
                d = car["target_dir"]
                car["turn_end_x"], car["turn_end_y"] = (
                    (car["x"], car["y"] + 30) if d == "Utara" else
                    (car["x"] - 30, car["y"]) if d == "Timur" else
                    (car["x"], car["y"] - 30) if d == "Selatan" else
                    (car["x"] + 30, car["y"])
                )

            if not (-30 < car["x"] < self.canvas_w + 30 and -30 < car["y"] < self.canvas_h + 30):
                self.canvas.delete(car["item"])
                self.cars.remove(car)

    def loop(self):
        while self.running:
            self.update_lights()
            self.move_cars()
            self.spawn_car()
            time.sleep(0.05)

if __name__ == "__main__":
    root = tk.Tk()
    TrafficLightGUI(root)
    root.mainloop()
