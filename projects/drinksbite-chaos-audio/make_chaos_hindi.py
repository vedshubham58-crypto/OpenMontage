# Head-chaos murmur v2: natural Hindi/Hinglish MALE voices (Kokoro), overlapping and building. Run: python3 make_chaos_hindi.py KOKORO_DIR
import sys, wave, numpy as np
from kokoro_onnx import Kokoro
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
KD = sys.argv[1]; SR = 48000; D = 12.0; N = int(D * SR)
rng = np.random.default_rng(7)
k = Kokoro(f"{KD}/kokoro-v1.0.onnx", f"{KD}/voices-v1.0.bin")
om, ps = k.get_voice_style("hm_omega"), k.get_voice_style("hm_psi")
# eight Indian male timbres: the two Hindi male voices plus blends with other male voices
VOICES = [om, ps, 0.65 * om + 0.35 * k.get_voice_style("am_adam"), 0.65 * ps + 0.35 * k.get_voice_style("am_michael"),
          0.6 * om + 0.4 * k.get_voice_style("am_onyx"), 0.6 * ps + 0.4 * k.get_voice_style("bm_george"),
          0.7 * om + 0.3 * k.get_voice_style("am_eric"), 0.7 * ps + 0.3 * k.get_voice_style("bm_lewis")]
LINES = ["यार, बहुत ऑयली है।", "भाई, कितनी कैलोरी है इसमें?", "जंक फूड मत खा।", "कल जिम में डबल रेप्स।", "पेट निकल आएगा।",
         "फ्राइड है क्या?", "डाइट का क्या हुआ?", "चीट डे है क्या आज?", "बस एक और सेट।", "मोटा हो जाएगा भाई।", "शुगर कितनी है?",
         "कार्ब्स, कार्ब्स, कार्ब्स।", "ट्रांस फैट होगा इसमें।", "बाद में पछताएगा।", "प्रोटीन कहाँ है?", "कल से पक्का डाइट।",
         "कोलेस्ट्रॉल बढ़ जाएगा।", "ऑयली, ऑयली, ऑयली।", "कैलोरी गिन।", "लेग डे स्किप मत कर।", "इतना तला हुआ?", "रहने दे भाई।",
         "फैट, फैट।", "और रेप्स मार।", "अरे, जंक फूड!", "ये तो पूरा तेल है।"]
def synth(text, voice, speed):
    s, sr = k.create(text, voice=voice, speed=speed, lang="hi")
    return resample_poly(np.asarray(s, dtype=float), SR // 1000 * 1, sr // 1000)
pitch = lambda x, f: resample_poly(x, int(round(100 / f)), 100)
bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
M = N + SR * 3
L, R, Lw, Rw = (np.zeros(M) for _ in range(4))
def place(x, t, g, pan, wet):
    a = int(t * SR); x = x[: M - a] * g; n = len(x)
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    L[a:a + n] += x * l * (1 - wet); R[a:a + n] += x * r * (1 - wet); Lw[a:a + n] += x * l * wet; Rw[a:a + n] += x * r * wet
t = 0.0
while t < D - 0.4:
    prog = t / D
    x = synth(rng.choice(LINES), VOICES[rng.integers(len(VOICES))], rng.uniform(0.95, 1.25))
    x = pitch(x, rng.uniform(0.93, 1.06))                      # small, natural pitch spread (male range)
    style = rng.choice(["mutter", "far", "near"], p=[0.45, 0.35, 0.2])
    if style == "mutter": x = lp(bp(x, 150, 5000), 3500) * 0.8; wet = 0.3
    elif style == "far": x = lp(x, 1900); wet = 0.75
    else: wet = 0.18
    place(x, t, (0.25 + 0.6 * prog) * rng.uniform(0.6, 1.0), rng.uniform(-0.95, 0.95), wet)
    t += rng.exponential(1.0 / (2.0 + 9.0 * prog ** 1.3))
for tt, text, vi in [(2.2, "कैलोरी।", 0), (4.6, "बहुत ऑयली है।", 1), (6.8, "जंक फूड।", 2), (8.9, "और ज़्यादा जिम रेप्स!", 4), (10.6, "फैट।", 0)]:
    place(synth(text, VOICES[vi], 0.95), tt, 1.0, rng.uniform(-0.2, 0.2), 0.12)
# living-room air so it sits in a real space
room = lp(rng.standard_normal(M), 600) * 0.004
ir_n = int(1.3 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 5.0); ir = lp(ir, 4500); ir /= np.sqrt((ir ** 2).sum())
L = L + fftconvolve(Lw, ir)[:M] * 0.8 + Lw * 0.35 + room; R = R + fftconvolve(Rw, ir)[:M] * 0.8 + Rw * 0.35 + room
m = np.stack([L[:N], R[:N]], 1)
m[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))[:, None]; m[-int(0.04 * SR):] *= np.linspace(1, 0, int(0.04 * SR))[:, None]
m = np.tanh(m / np.abs(m).max() * 1.3) / np.tanh(1.3)
with wave.open("chaos2-raw.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 0.95 * 32767).astype("<i2").tobytes())
print("ok")
