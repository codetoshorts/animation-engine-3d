"""Light looks used per shot. Pure data (no bpy), so shots.json can name them: "look": "morning".

kelvin     sun colour temperature        elev   sun elevation (deg)       energy  sun strength
angle      sun disc size (soft shadows)  fill   blue fill strength        fill_color
sky        4 sky colours horizon->zenith clouds 0..1                     sat     saturation boost (optics)
haze       mist amount 0..1              haze_color, haze_start, haze_depth (m)
side       where the sun comes from, relative to the camera (deg): 40 = behind-left, 130 = behind-right, 270 = backlight
"""
MORNING = dict(kelvin=4600, elev=24, energy=8.6, angle=.8, fill=1.12, fill_color="#7f8fe0", sat=1.16,
               sky=("#f3dcc6", "#cdd3e2", "#8fb2dc", "#5486c8"), clouds=.55, haze=.62, haze_color="#bcc2e2",
               haze_start=8, haze_depth=55, side=60)
OVERCAST = dict(MORNING, kelvin=5200, elev=34, energy=6.0, angle=4, fill=1.30, fill_color="#8795d8",
                sky=("#efd8c8", "#d2cdd8", "#9fb0d0", "#7390bd"), clouds=.95, sat=1.14)
GOLDEN = dict(MORNING, kelvin=3700, elev=19, energy=11, fill=1.02, fill_color="#6f7ce0",
              sky=("#ffe2ac", "#fbd0a0", "#b4bcd8", "#6d97d0"), clouds=.5, sat=1.18)
INTERIOR = dict(MORNING, kelvin=4600, elev=34, energy=9.5, fill=1.0, fill_color="#6a7cd8", sat=1.10, haze=0.0)
SNOW = dict(MORNING, kelvin=4250, sky=("#fbdcb4", "#ecd0c8", "#b3bcd8", "#7c9ac6"), haze_color="#dccfda",
            haze_start=7, haze_depth=42, haze=.66)

LOOKS = {"morning": MORNING, "overcast": OVERCAST, "golden": GOLDEN, "interior": INTERIOR, "snow": SNOW}


def get(name_or_dict, **over):
    d = LOOKS[name_or_dict] if isinstance(name_or_dict, str) else name_or_dict
    return dict(d, **over)
