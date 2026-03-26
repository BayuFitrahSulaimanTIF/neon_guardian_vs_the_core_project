import math
import random
from array import array
from typing import Dict, List, Optional

import pygame

from .constants import AUDIO_SAMPLE_RATE


class SoundManager:
    def __init__(self):
        self.enabled = False
        self.sounds: Dict[str, pygame.mixer.Sound] = {}
        self.last_played: Dict[str, int] = {}
        self.music_channel: Optional[pygame.mixer.Channel] = None
        self.ambient_channel: Optional[pygame.mixer.Channel] = None
        self.boss_warning_timer = 0
        self._setup_audio()

    def _setup_audio(self) -> None:
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=AUDIO_SAMPLE_RATE, size=-16, channels=2, buffer=512)
            pygame.mixer.set_num_channels(24)
            self.music_channel = pygame.mixer.Channel(0)
            self.ambient_channel = pygame.mixer.Channel(1)
            self.sounds = {
                "bullet": self._build_bullet_sound(),
                "laser": self._build_laser_sound(),
                "explosion": self._build_explosion_sound(),
                "boss_explosion": self._build_boss_explosion_sound(),
                "pickup": self._build_pickup_sound(),
                "damage": self._build_damage_sound(),
                "music": self._build_music_loop(),
                "ambient": self._build_ambient_loop(),
            }
            self.enabled = True
        except pygame.error:
            self.enabled = False
            self.sounds = {}

    def _envelope(self, progress: float, attack: float, release: float) -> float:
        if progress <= attack:
            return progress / max(attack, 0.001)
        if progress >= 1.0 - release:
            return max(0.0, (1.0 - progress) / max(release, 0.001))
        return 1.0

    def _make_sound_from_mono(self, samples: List[float], volume: float = 1.0, pan: float = 0.0) -> pygame.mixer.Sound:
        left_gain = volume * (1.0 - max(0.0, pan))
        right_gain = volume * (1.0 + min(0.0, pan))
        buffer = array("h")
        for sample in samples:
            clamped = max(-1.0, min(1.0, sample))
            left = int(max(-32767, min(32767, clamped * left_gain * 32767)))
            right = int(max(-32767, min(32767, clamped * right_gain * 32767)))
            buffer.append(left)
            buffer.append(right)
        return pygame.mixer.Sound(buffer=buffer.tobytes())

    def _generate_tone(
        self,
        duration: float,
        start_freq: float,
        end_freq: Optional[float] = None,
        waveform: str = "sine",
        volume: float = 0.5,
        vibrato: float = 0.0,
        vibrato_depth: float = 0.0,
        noise_amount: float = 0.0,
        attack: float = 0.05,
        release: float = 0.2,
    ) -> List[float]:
        sample_count = max(1, int(AUDIO_SAMPLE_RATE * duration))
        if end_freq is None:
            end_freq = start_freq
        data: List[float] = []
        phase = 0.0
        for index in range(sample_count):
            progress = index / sample_count
            freq = start_freq + (end_freq - start_freq) * progress
            if vibrato:
                freq += math.sin(2 * math.pi * vibrato * (index / AUDIO_SAMPLE_RATE)) * vibrato_depth
            freq = max(20.0, freq)
            phase += 2 * math.pi * freq / AUDIO_SAMPLE_RATE
            position = (phase / (2 * math.pi)) % 1.0
            if waveform == "sine":
                wave = math.sin(phase)
            elif waveform == "square":
                wave = 1.0 if math.sin(phase) >= 0 else -1.0
            elif waveform == "triangle":
                wave = 2.0 * abs(2.0 * position - 1.0) - 1.0
            elif waveform == "saw":
                wave = 2.0 * position - 1.0
            else:
                wave = 0.0
            if noise_amount:
                wave = (wave * (1.0 - noise_amount)) + (random.uniform(-1.0, 1.0) * noise_amount)
            env = self._envelope(progress, attack, release)
            data.append(wave * env * volume)
        return data

    def _mix_layers(self, *layers: List[float]) -> List[float]:
        max_len = max(len(layer) for layer in layers)
        mixed = [0.0] * max_len
        for layer in layers:
            for index, sample in enumerate(layer):
                mixed[index] += sample
        peak = max(1.0, max(abs(sample) for sample in mixed))
        return [sample / peak for sample in mixed]

    def _place_note(self, track: List[float], start_index: int, note: List[float]) -> None:
        limit = min(len(track), start_index + len(note))
        for index in range(start_index, limit):
            track[index] += note[index - start_index]

    def _build_bullet_sound(self) -> pygame.mixer.Sound:
        tone = self._generate_tone(0.08, 980, 520, waveform="square", volume=0.55, attack=0.02, release=0.55)
        click = self._generate_tone(0.04, 1800, 1200, waveform="triangle", volume=0.30, attack=0.01, release=0.65)
        return self._make_sound_from_mono(self._mix_layers(tone, click), volume=0.45, pan=-0.05)

    def _build_laser_sound(self) -> pygame.mixer.Sound:
        beam = self._generate_tone(0.16, 1450, 620, waveform="saw", volume=0.60, vibrato=11, vibrato_depth=20, attack=0.03, release=0.35)
        shimmer = self._generate_tone(0.16, 2200, 1100, waveform="sine", volume=0.28, attack=0.01, release=0.45)
        return self._make_sound_from_mono(self._mix_layers(beam, shimmer), volume=0.42, pan=0.08)

    def _build_explosion_sound(self) -> pygame.mixer.Sound:
        blast = self._generate_tone(0.34, 180, 55, waveform="triangle", volume=0.60, noise_amount=0.45, attack=0.01, release=0.75)
        rumble = self._generate_tone(0.34, 75, 38, waveform="sine", volume=0.34, attack=0.01, release=0.78)
        return self._make_sound_from_mono(self._mix_layers(blast, rumble), volume=0.60)

    def _build_boss_explosion_sound(self) -> pygame.mixer.Sound:
        crash = self._generate_tone(0.65, 170, 35, waveform="saw", volume=0.62, noise_amount=0.58, attack=0.01, release=0.82)
        sub = self._generate_tone(0.65, 50, 22, waveform="sine", volume=0.40, attack=0.01, release=0.86)
        return self._make_sound_from_mono(self._mix_layers(crash, sub), volume=0.68)

    def _build_pickup_sound(self) -> pygame.mixer.Sound:
        rise = self._generate_tone(0.12, 720, 1260, waveform="triangle", volume=0.40, attack=0.03, release=0.35)
        sparkle = self._generate_tone(0.08, 1400, 1800, waveform="sine", volume=0.18, attack=0.02, release=0.45)
        return self._make_sound_from_mono(self._mix_layers(rise, sparkle), volume=0.40, pan=0.05)

    def _build_damage_sound(self) -> pygame.mixer.Sound:
        hit = self._generate_tone(0.12, 280, 120, waveform="square", volume=0.42, noise_amount=0.18, attack=0.01, release=0.70)
        return self._make_sound_from_mono(hit, volume=0.44)

    def _build_music_loop(self) -> pygame.mixer.Sound:
        beat = 0.25
        melody_notes = [
            659.25, 783.99, 880.00, 783.99,
            659.25, 587.33, 523.25, 587.33,
            659.25, 783.99, 987.77, 783.99,
            659.25, 587.33, 523.25, 440.00,
        ]
        bass_notes = [164.81, 196.00, 130.81, 146.83] * 4
        length = int((len(melody_notes) * beat + 0.1) * AUDIO_SAMPLE_RATE)
        melody_track = [0.0] * length
        bass_track = [0.0] * length
        pulse_track = [0.0] * length

        for index, freq in enumerate(melody_notes):
            note = self._generate_tone(beat * 0.92, freq, freq, waveform="triangle", volume=0.30, vibrato=5, vibrato_depth=6, attack=0.03, release=0.22)
            self._place_note(melody_track, int(index * beat * AUDIO_SAMPLE_RATE), note)

        for index, freq in enumerate(bass_notes):
            note = self._generate_tone(beat * 0.96, freq, freq, waveform="sine", volume=0.22, attack=0.02, release=0.18)
            self._place_note(bass_track, int(index * beat * AUDIO_SAMPLE_RATE), note)

        for index in range(len(melody_notes) * 2):
            click = self._generate_tone(0.05, 1200, 900, waveform="square", volume=0.05, attack=0.01, release=0.60)
            self._place_note(pulse_track, int(index * beat * 0.5 * AUDIO_SAMPLE_RATE), click)

        return self._make_sound_from_mono(self._mix_layers(melody_track, bass_track, pulse_track), volume=0.32)

    def _build_ambient_loop(self) -> pygame.mixer.Sound:
        duration = 6.0
        hum = self._generate_tone(duration, 72, 78, waveform="sine", volume=0.30, vibrato=0.22, vibrato_depth=3, attack=0.08, release=0.08)
        shimmer = self._generate_tone(duration, 210, 240, waveform="triangle", volume=0.14, vibrato=0.35, vibrato_depth=5, attack=0.08, release=0.08)
        noise = self._generate_tone(duration, 1, 1, waveform="sine", volume=0.0)
        for index in range(len(noise)):
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * 0.32 * (index / AUDIO_SAMPLE_RATE))
            noise[index] = random.uniform(-1.0, 1.0) * 0.04 * pulse
        return self._make_sound_from_mono(self._mix_layers(hum, shimmer, noise), volume=0.24)

    def start_background_audio(self) -> None:
        if not self.enabled:
            return
        if self.music_channel and not self.music_channel.get_busy():
            self.music_channel.set_volume(0.42)
            self.music_channel.play(self.sounds["music"], loops=-1)
        if self.ambient_channel and not self.ambient_channel.get_busy():
            self.ambient_channel.set_volume(0.52)
            self.ambient_channel.play(self.sounds["ambient"], loops=-1)

    def play(self, sound_name: str, cooldown_ms: int = 0) -> None:
        if not self.enabled or sound_name not in self.sounds:
            return
        now = pygame.time.get_ticks()
        if cooldown_ms > 0 and now - self.last_played.get(sound_name, -cooldown_ms) < cooldown_ms:
            return
        self.last_played[sound_name] = now
        channel = pygame.mixer.find_channel(True)
        if channel is None:
            return
        if sound_name == "boss_explosion":
            channel.set_volume(0.9)
        elif sound_name == "explosion":
            channel.set_volume(0.75)
        else:
            channel.set_volume(1.0)
        channel.play(self.sounds[sound_name])
