import tkinter as tk
import random, time, threading

CLR_BG = "#000000"
CLR_ROAD = "#494949"
CLR_CAR = ["#AEAEAE", "#3498db", "#2ecc71", "#f1c40f", "#9b59b6"]

GREEN_PHASE, YELLOW_PHASE, RED_PHASE = 10, 2, 12
LANE_WIDTH, INTERP_STEPS = 120, 20

class TrafficLightGUI:
    def __init__(self, root):
        """
        Inisialisasi kelas TrafficLightGUI.
        Membuat antarmuka grafis dan semua elemen lalu lintas termasuk jalan, lampu lalu lintas, dan mobil.
        """
        self.root = root
        root.title("Lampu Lalu Lintas")
        root.configure(bg=CLR_BG)

        self.canvas_w = self.canvas_h = 700  # Lebar dan tinggi kanvas
        self.center_x = self.center_y = self.canvas_w // 2  # Koordinat pusat kanvas
        self.fixed_speed = 5.0  # Kecepatan standar mobil
        self.running = True  # Status aplikasi berjalan

        # Membuat kanvas tempat semua elemen akan digambar
        self.canvas = tk.Canvas(root, width=self.canvas_w, height=self.canvas_h, bg="#1e1e1e", highlightthickness=0)
        self.canvas.pack()
        self.draw_road()

        # Menentukan posisi lampu lalu lintas di setiap arah
        offset = 80
        self.light_pos = {
            "Utara": (self.center_x, offset),
            "Timur": (self.canvas_w - offset, self.center_y),
            "Selatan": (self.center_x, self.canvas_h - offset),
            "Barat": (offset, self.center_y)
        }

        # Membuat lampu lalu lintas di setiap arah
        self.lights = {
            d: {
                "circle": self.canvas.create_oval(x-25, y-25, x+25, y+25, fill="black"),  # Lingkaran lampu
                "label": self.canvas.create_text(x, y+35, text=d, fill="white", font=("Arial", 10))  # Label arah
            } for d, (x, y) in self.light_pos.items()
        }

        self.dirs = ["Utara", "Timur", "Selatan", "Barat"]  # Daftar arah
        self.current_green, self.sequence_index = "Utara", 0  # Arah dengan lampu hijau saat ini dan indeks urutannya
        self.cars = []  # Daftar mobil yang sedang berada di jalan
        self.spawn_timer = time.monotonic()  # Waktu pembuatan mobil terakhir
        self.next_light_change = time.monotonic() + GREEN_PHASE  # Waktu pergantian lampu berikutnya
        self.reset_lights()

        # Memulai thread untuk menjalankan loop utama simulasi
        threading.Thread(target=self.loop, daemon=True).start()

    def draw_road(self):
        """
        Menggambar jalan dan garis tengah di kanvas.
        Membuat dua persegi panjang yang menyilang untuk menunjukkan persimpangan jalan.
        """
        r = 120
        cx, cy = self.center_x, self.center_y
        # Menggambar jalan horizontal
        self.canvas.create_rectangle(0, cy - r, self.canvas_w, cy + r, fill=CLR_ROAD, outline="")
        # Menggambar jalan vertikal
        self.canvas.create_rectangle(cx - r, 0, cx + r, self.canvas_h, fill=CLR_ROAD, outline="")
        # Menggambar garis putus-putus di tengah jalan
        for line in [(0, cy, cx - r, cy), (cx + r, cy, self.canvas_w, cy),
                     (cx, 0, cx, cy - r), (cx, cy + r, cx, self.canvas_h)]:
            self.canvas.create_line(*line, fill="white", width=2)

    def reset_lights(self):
        """
        Mengatur ulang status lampu lalu lintas.
        Menetapkan lampu hijau untuk arah saat ini dan lampu merah untuk arah lainnya.
        """
        self.lights_state = {d: {"color": "green" if d == self.current_green else "red"} for d in self.dirs}
        self.update_lights_display()

    def update_lights_display(self):
        """
        Memperbarui tampilan lampu lalu lintas di kanvas berdasarkan status saat ini.
        Mengganti warna lingkaran lampu sesuai dengan status hijau/kuning/merah.
        """
        for d, data in self.lights_state.items():
            self.canvas.itemconfig(self.lights[d]["circle"], fill=data["color"])

    def update_lights(self):
        """
        Memperbarui status lampu lalu lintas sesuai dengan fase yang telah ditentukan.
        Fungsi ini mengatur transisi lampu dari hijau ke kuning ke merah dan memindahkan
        lampu hijau ke arah berikutnya dalam urutan.
        """
        now = time.monotonic()
        if now < self.next_light_change: return
        cur_color = self.lights_state[self.current_green]["color"]
        if cur_color == "green":
            # Ganti lampu hijau menjadi kuning
            self.lights_state[self.current_green]["color"] = "yellow"
            self.next_light_change = now + YELLOW_PHASE
        elif cur_color == "yellow":
            # Ganti lampu kuning menjadi merah dan pindahkan ke arah berikutnya
            self.lights_state[self.current_green]["color"] = "red"
            self.sequence_index = (self.sequence_index + 1) % len(self.dirs)
            self.current_green = self.dirs[self.sequence_index]
            self.lights_state[self.current_green]["color"] = "green"
            self.next_light_change = now + GREEN_PHASE
        self.update_lights_display()

    def get_turn_vector(self, tgt):
        """
        Mengembalikan vektor arah untuk mobil yang ingin berbelok ke arah tertentu.
        Vektor ini digunakan untuk menghitung pergerakan mobil saat belok.
        """
        return {"Utara": (0, 1), "Timur": (-1, 0), "Selatan": (0, -1), "Barat": (1, 0)}[tgt]

    def spawn_car(self):
        """
        Membuat mobil baru di tepi jalan secara acak.
        Fungsi ini menentukan arah asal, warna, kecepatan, dan arah tujuan mobil.
        """
        now = time.monotonic()
        # Membatasi jumlah mobil dan interval pembuatan mobil
        if now - self.spawn_timer < 1.5 or len(self.cars) >= 24: return
        self.spawn_timer = now
        src = random.choice(self.dirs)  # Arah asal mobil
        color = random.choice(CLR_CAR)  # Warna mobil
        speed = self.fixed_speed * random.uniform(0.8, 1.2)  # Kecepatan mobil
        # Menentukan arah belok dengan probabilitas: lurus 50%, kiri 25%, kanan 25%
        turn = random.choices(["left", "straight", "right"], weights=[0.25, 0.5, 0.25])[0]
        idx = self.dirs.index(src)
        # Menentukan arah tujuan berdasarkan arah asal dan belokan
        tgt = self.dirs[(idx + (1 if turn == "left" else -1 if turn == "right" else 2)) % 4]
        # Offset untuk menempatkan mobil di jalur kiri/kanan
        lane_offset = -60 if src in ("Utara", "Timur") else 60

        pos = {
            "Utara": (self.center_x + lane_offset, -20, 0, 1),  # x, y, dx, dy
            "Timur": (self.canvas_w + 20, self.center_y + lane_offset, -1, 0),
            "Selatan": (self.center_x + lane_offset, self.canvas_h + 20, 0, -1),
            "Barat": (-20, self.center_y + lane_offset, 1, 0)
        }
        x, y, dx, dy = pos[src]
        # Membuat objek mobil baru
        car = {"x": x, "y": y, "dx": dx, "dy": dy, "dir": src, "target_dir": tgt,
               "color": color, "speed": speed, "state": "straight", "step": 0}
        # Membuat persegi panjang sebagai representasi mobil di kanvas
        car["item"] = self.canvas.create_rectangle(x-15, y-15, x+15, y+15, fill=color, outline="")
        self.cars.append(car)  # Menambahkan mobil ke daftar mobil

    def should_stop(self, car):
        """
        Mengecek apakah mobil harus berhenti karena lampu merah.
        Fungsi ini menentukan apakah mobil berada di dekat persimpangan dan lampu sedang merah.
        """
        if self.lights_state[car["dir"]]["color"] == "green": return False  # Tidak perlu berhenti jika lampu hijau
        stop_dist = 140  # Jarak minimal dari persimpangan untuk mulai mengecek
        cx, cy = self.center_x, self.center_y
        # Mengecek apakah mobil berada dalam zona berhenti berdasarkan arahnya
        dirs = {
            "Utara": (cy - stop_dist <= car["y"] <= cy - stop_dist + 20),  # Mobil dari utara
            "Timur": (cx + stop_dist - 40 <= car["x"] <= cx + stop_dist),  # Mobil dari timur
            "Selatan": (cy + stop_dist - 20 <= car["y"] <= cy + stop_dist),  # Mobil dari selatan
            "Barat": (cx - stop_dist <= car["x"] <= cx - stop_dist + 20)  # Mobil dari barat
        }
        return dirs[car["dir"]]

    def car_ahead(self, car):
        """
        Mengecek apakah ada mobil lain di depan mobil saat ini.
        Fungsi ini digunakan untuk mencegah tabrakan antar mobil dalam satu jalur.
        """
        for other in self.cars:
            # Lewati jika ini mobil yang sama, berbeda jalur, atau sedang belok
            if other is car or other["dir"] != car["dir"] or other["state"] == "turning": continue
            # Hitung jarak antara mobil saat ini dan mobil lain
            dx, dy = other["x"] - car["x"], other["y"] - car["y"]
            # Jika hasil dot product antara arah dan jarak positif dan dalam jarak tertentu, ada mobil di depan
            if 0 < dx * car["dx"] + dy * car["dy"] < 50: return True
        return False

    def move_cars(self):
        """
        Menggerakkan semua mobil di jalan sesuai dengan arah dan kecepatannya.
        Fungsi ini juga menangani belokan mobil dan penghapusan mobil yang keluar dari kanvas.
        """
        for car in self.cars[:]:
            # Memproses mobil yang sedang belok
            if car["state"] == "turning":
                if car["step"] < INTERP_STEPS:
                    # Menggunakan interpolasi untuk gerakan belokan yang halus
                    t = car["step"] / INTERP_STEPS
                    x = car["turn_start_x"] + t * (car["turn_end_x"] - car["turn_start_x"])
                    y = car["turn_start_y"] + t * (car["turn_end_y"] - car["turn_start_y"])
                    # Memperbarui posisi persegi panjang mobil di kanvas
                    self.canvas.coords(car["item"], x-15, y-15, x+15, y+15)
                    car["step"] += 1
                    continue
                # Setelah selesai belok, kembali ke gerakan lurus
                car.update({"state": "straight", "dx": car["final_dx"], "dy": car["final_dy"],
                            "x": car["turn_end_x"], "y": car["turn_end_y"]})

            # Jika mobil harus berhenti karena lampu merah atau ada mobil di depan, lewati
            if self.should_stop(car) or self.car_ahead(car): continue

            # Memindahkan mobil sesuai arah dan kecepatan
            car["x"] += car["dx"] * car["speed"]
            car["y"] += car["dy"] * car["speed"]
            # Memperbarui posisi persegi panjang mobil di kanvas
            self.canvas.coords(car["item"], car["x"] - 15, car["y"] - 15, car["x"] + 15, car["y"] + 15)

            # Deteksi apakah mobil telah mencapai persimpangan dan perlu berbelok
            if car["target_dir"] != car["dir"] and car["state"] == "straight" and abs(car["x"] - self.center_x) + abs(car["y"] - self.center_y) < 20:
                # Persiapan untuk belokan
                car.update({"state": "turning", "step": 0, "turn_start_x": car["x"], "turn_start_y": car["y"],
                            "final_dx": self.get_turn_vector(car["target_dir"])[0],
                            "final_dy": self.get_turn_vector(car["target_dir"])[1]})
                d = car["target_dir"]
                # Menentukan titik akhir belokan berdasarkan arah tujuan
                car["turn_end_x"], car["turn_end_y"] = (
                    (car["x"], car["y"] + 30) if d == "Utara" else
                    (car["x"] - 30, car["y"]) if d == "Timur" else
                    (car["x"], car["y"] - 30) if d == "Selatan" else
                    (car["x"] + 30, car["y"])
                )

            # Hapus mobil jika telah keluar dari area kanvas
            if not (-30 < car["x"] < self.canvas_w + 30 and -30 < car["y"] < self.canvas_h + 30):
                self.canvas.delete(car["item"])
                self.cars.remove(car)

    def loop(self):
        """
        Loop utama simulasi yang berjalan secara terus-menerus di thread terpisah.
        Fungsi ini memperbarui status lampu lalu lintas, menggerakkan mobil, dan membuat mobil baru.
        """
        while self.running:
            self.update_lights()  # Memperbarui status lampu
            self.move_cars()     # Menggerakkan mobil-mobil yang ada
            self.spawn_car()     # Membuat mobil baru secara acak
            time.sleep(0.05)     # Penundaan agar tidak terlalu cepat

if __name__ == "__main__":
    root = tk.Tk()
    TrafficLightGUI(root)
    root.mainloop()
