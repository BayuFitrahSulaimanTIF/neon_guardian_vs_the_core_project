# Neon Guardian vs The Core

## Ringkasan
Project ini adalah versi `.zip` yang sudah dipisah menjadi beberapa file Python tanpa mengubah:
- tema game
- judul game
- cara logika game berjalan

Judul game tetap: **Neon Guardian vs The Core**

## Ketentuan Project
Project ini tetap memenuhi ketentuan berikut:
1. Game dibuat menggunakan Python dan Pygame.
2. Program menerapkan konsep PBO (class dan object).
3. Wajib menggunakan inheritance minimal satu kali.
4. Game harus dapat dijalankan tanpa error.
5. Game memiliki player atau karakter utama.
6. Game memiliki objek lain seperti musuh, rintangan, item, atau objek interaktif lainnya.
7. Struktur kode rapi dan mudah dipahami.
8. Tema game bebas dan kreatif.

## Struktur File
```text
neon_guardian_project/
├── main.py
├── README.md
└── neon_guardian/
    ├── __init__.py
    ├── constants.py
    ├── utils.py
    ├── entities.py
    ├── audio.py
    └── game.py
```

## Fungsi Tiap File
- `main.py` → titik masuk program.
- `neon_guardian/constants.py` → semua konstanta game.
- `neon_guardian/utils.py` → helper untuk warna, glow, polygon, dan efek thruster.
- `neon_guardian/entities.py` → semua class object game seperti player, enemy, boss, bullet, item, dan particle.
- `neon_guardian/audio.py` → pengelolaan efek suara dan musik.
- `neon_guardian/game.py` → game loop, update, collision, wave, boss, UI, dan rendering.

## Cara Menjalankan
1. Pastikan Python 3 sudah terpasang.
2. Install Pygame:
   ```bash
   pip install pygame
   ```
3. Jalankan file utama:
   ```bash
   python main.py
   ```

## Kontrol
- **Panah / WASD** → gerak
- **SPACE** → menembak
- **R** → restart saat game over
- **ESC** → keluar game

## Logika Game Tetap Sama
Logika inti game **tidak diubah**:
- Player mengendalikan pesawat utama.
- Player melawan musuh per wave.
- Setiap 10 wave muncul boss.
- Musuh yang kalah bisa menjatuhkan item.
- Player bisa memperoleh power, shield, drone, dan life.
- Jika HP/life habis maka game over.
- Jika seluruh stage selesai maka mission accomplished.

## Catatan
Project ini hanya dipisah menjadi file-file yang lebih rapi. Isi logika inti, tema, dan judul game tetap sama seperti kode sumber awal.
