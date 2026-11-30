# Head-chaos murmur: many voices overlapping (diet-guilt phrases), building to a crescendo. Run: python3 make_chaos.py VOICE_DIR
import sys, io, wave, numpy as np
from piper import PiperVoice
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
VD = sys.argv[1]; SR = 48000; D = 12.0; N = int(D * SR)
rng = np.random.default_rng(42)
EN = ["Too oily.", "So many calories.", "Junk food.", "More gym reps!", "Fat.", "Is it fried?", "Carbs.", "Cheat day?",
      "Diet starts Monday.", "Count your macros.", "Deep fried.", "Unhealthy.", "One more set.", "Sugar.", "You'll regret it.",
      "Cardio tomorrow.", "Trans fat.", "Cholesterol.", "Calories, calories.", "Skip it.", "Oily, oily, oily.", "Burn it off.",
      "How many calories?", "Leg day.", "Belly fat.", "Junk!", "Guilt.", "Protein?"]
HI = ["बहुत ऑयली है।", "कितनी कैलोरी है?", "जंक फूड।", "जिम जाना पड़ेगा।", "मोटा हो जाएगा।", "तला हुआ है।", "कल से डाइट।", "और रेप्स मारो।"]
VOICES = {"en": ["en_US-lessac-medium", "en_US-ryan-medium", "en_US-amy-medium", "en_GB-alan-medium", "en_US-joe-medium", "en_US-kristin-medium"],
          "hi": ["hi_IN-pratham-medium", "hi_IN-priyamvada-medium"]}
loaded = {}
def synth(vname, text, speed):
    if vname not in loaded: loaded[vname] = PiperVoice.load(f"{VD}/{vname}.onnx")
    v = loaded[vname]; buf = io.BytesIO()
    from piper import SynthesisConfig
    with wave.open(buf, "wb") as w: v.synthesize_wav(text, w, syn_config=SynthesisConfig(length_scale=speed))
    buf.seek(0)
    with wave.open(buf) as w: sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768.0
    return resample_poly(x, SR, sr)
def pitch(x, f):                      # tape-style pitch/speed change
    up, dn = int(round(100 / f)), 100
    return resample_poly(x, up, dn)
bp = lambda x, lo, hi: sosfilt(butter(2, [lo, hi], "band", fs=SR, output="sos"), x)
lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x)
L = np.zeros(N + SR * 3); R = np.zeros(N + SR * 3); Lw = np.zeros_like(L); Rw = np.zeros_like(R)
def place(x, t, g, pan, wet):
    a = int(t * SR); x = x * g; n = len(x)
    l, r = np.sqrt(0.5 * (1 - pan)), np.sqrt(0.5 * (1 + pan))
    L[a:a + n] += x * l * (1 - wet); R[a:a + n] += x * r * (1 - wet)
    Lw[a:a + n] += x * l * wet; Rw[a:a + n] += x * r * wet
# background crowd: density and level rise across the clip
t = 0.0
while t < D - 0.4:
    prog = t / D
    lang = "hi" if rng.random() < 0.25 else "en"
    text = rng.choice(HI if lang == "hi" else EN); vname = rng.choice(VOICES[lang])
    x = synth(vname, text, rng.uniform(0.85, 1.15)); x = pitch(x, rng.uniform(0.86, 1.18))
    style = rng.choice(["whisper", "far", "near"], p=[0.4, 0.4, 0.2])
    if style == "whisper": x = bp(x, 900, 6000) * 0.8; wet = 0.35
    elif style == "far": x = lp(x, 2200); wet = 0.7
    else: wet = 0.2
    g = (0.18 + 0.55 * prog) * rng.uniform(0.6, 1.0)
    place(x, t, g, rng.uniform(-0.95, 0.95), wet)
    t += rng.exponential(1.0 / (1.6 + 9.0 * prog ** 1.4))
# intrusive thoughts: a few close, dry, centred-ish phrases that cut through
for tt, (lang, text, vname) in [(2.2, ("en", "Calories.", "en_US-ryan-medium")), (4.6, ("hi", "बहुत ऑयली है।", "hi_IN-priyamvada-medium")),
                                 (6.8, ("en", "Junk food.", "en_US-kristin-medium")), (8.9, ("en", "More gym reps!", "en_US-joe-medium")),
                                 (10.6, ("en", "Fat.", "en_GB-alan-medium"))]:
    x = synth(vname, text, 0.95); place(x, tt, 0.95, rng.uniform(-0.25, 0.25), 0.12)
# room reverb
ir_n = int(1.6 * SR); ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 4.0); ir = lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
L = L + fftconvolve(Lw, ir)[:len(L)] * 0.9 + Lw * 0.3; R = R + fftconvolve(Rw, ir)[:len(R)] * 0.9 + Rw * 0.3
m = np.stack([L[:N], R[:N]], 1)
m[:int(0.3 * SR)] *= np.linspace(0, 1, int(0.3 * SR))[:, None]
m[-int(0.04 * SR):] *= np.linspace(1, 0, int(0.04 * SR))[:, None]     # hard stop at the end
m = np.tanh(m / np.abs(m).max() * 1.4) / np.tanh(1.4)
with wave.open("chaos-raw.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m * 0.95 * 32767).astype("<i2").tobytes())
print("ok")
