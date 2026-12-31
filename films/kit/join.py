"""Join finished shots with cuts, soft flashes, a star and a paw print; the sound crossfades together with the picture.

NAMED lists the ways into a scene that a film can ask for in its TABLE. Any transition that ffmpeg's xfade knows works too."""
from __future__ import annotations

import math

from tools import FPS, HEIGHT, WIDTH, program

GOLD, DARK, VIOLET, STARLIGHT, TONGUE = (205, 74, 153), (16, 128, 128), (190, 160, 150), (150, 146, 118), (108, 127, 155)       # Y, U, V
PADS = [(0.0, 0.0, 0.50, 0.42, 0.0), (0.60, -0.44, 0.17, 0.26, 0.35), (0.23, -0.78, 0.18, 0.28, 0.12)]     # a paw: middle, half axes and lean of the big pad and of two toes (the other two mirror them)


def through(colour: tuple[int, int, int]) -> str:
    """A transition that sinks the old picture into one flat colour and lets the new one rise out of it."""
    def plane(c: int) -> str:
        return f"if(gt(P,0.5),A*(2*P-1)+{c}*(2-2*P),B*(1-2*P)+{c}*2*P)"
    y, u, v = colour
    return f"custom:expr='if(eq(PLANE,0),{plane(y)},if(eq(PLANE,1),{plane(u)},{plane(v)}))'"


def reach(angle: float, inner: float = 0.5) -> float:
    """How far a five-pointed star reaches in one direction: 1 at its five tips, less in the notches. Angle 0 points up."""
    fifth = 2 * math.pi / 5
    off = abs((angle + fifth / 2) % fifth - fifth / 2)
    return inner * math.sin(fifth / 2) / (inner * math.sin(fifth / 2 - off) + math.sin(off))


def star(inner: float = 0.5, size: float = 1290, edge: float = 13, centre: tuple[float, float] = (0.5, 0.5)) -> str:
    """A star that grows from its centre (parts of width and height) and shows the new picture inside a glowing golden outline (for 720x960).
    The formula keeps nothing in ffmpeg's st()/ld() memory: several threads share it, and that speckled the picture."""
    half = math.pi / 5
    rise, run = inner * math.sin(half), 1 - inner * math.cos(half)
    lean, top = math.atan2(rise, run), rise / math.hypot(rise, run) * size
    x, y0 = f"(X-W*{centre[0]})", f"(Y-H*{centre[1]})"
    angle = f"abs(mod(atan2({x},-{y0})+(1-P)*0.6+{2 * math.pi + half:.5f},{2 * half:.5f})-{half:.5f})"
    depth = f"((1-P)*(1-P)*{top:.3f}/sin({angle}+{lean:.5f})-hypot({x},{y0}))"        # pixels inside the star; negative outside
    y, u, v = GOLD
    paint, glow = f"if(eq(PLANE,0),{y},if(eq(PLANE,1),{u},{v}))", f"(1-abs({depth})/{edge})"
    new = f"if(gt({depth},0),B,A)"
    return f"custom:expr='if(lt(abs({depth}),{edge}),{new}*(1-{glow})+{paint}*{glow},{new})'"


def pad(middle_x: float, middle_y: float, a: float, b: float, lean: float, x: str, y: str, size: str) -> str:
    """How many pixels a point lies inside one oval of the paw (negative outside), as an ffmpeg formula."""
    u, v = f"(abs({x})-{middle_x}*{size})", f"({y}-{middle_y}*{size})"
    along, across = f"({u}*{math.cos(lean):.4f}+{v}*{math.sin(lean):.4f})", f"({v}*{math.cos(lean):.4f}-{u}*{math.sin(lean):.4f})"
    return f"{min(a, b)}*({size}-hypot({along}/{a},{across}/{b}))"


def paw(size: float = 1900, edge: float = 13, centre: tuple[float, float] = (0.5, 0.6), lean: float = 0.22) -> str:
    """A paw print that grows from its big pad and shows the new picture inside a glowing golden outline (for 720x960)."""
    dx, dy, grown = f"(X-W*{centre[0]})", f"(Y-H*{centre[1]})", f"((1-P)*(1-P)*{size})"
    x, y0 = f"({dx}*{math.cos(lean):.4f}+{dy}*{math.sin(lean):.4f})", f"({dy}*{math.cos(lean):.4f}-{dx}*{math.sin(lean):.4f})"
    big, outer, inner = (pad(*p, x, y0, grown) for p in PADS)
    toes = f"max({outer},{inner})"
    depth = f"max({big},{toes})"
    y, u, v = GOLD
    paint, glow = f"if(eq(PLANE,0),{y},if(eq(PLANE,1),{u},{v}))", f"(1-abs({depth})/{edge})"
    rim = f"if(gt({depth},0),B,A)*(1-{glow})+{paint}*{glow}"
    return f"custom:expr='if(gt({big},{edge}),B,if(lt({depth},-{edge}),A,if(gt({toes},{edge}),B,{rim})))'"        # the cheapest question first: most points need only one oval


NAMED = {
    "paw": paw(),                       # a golden paw print grows and shows the new scene; about 0.6 s
    "lick": through(TONGUE),            # the pink of a tongue on the lens; 0.3 s
    "dip": through(DARK),               # through black: a new chapter, or between two scenes of the same person; 0.5 to 0.8 s
    "violet": through(VIOLET),          # a soft violet flash
    "starlight": through(STARLIGHT),    # a soft pale blue flash: back to Syl; 0.4 s
    "star": star(),                     # a golden star grows from the middle; about 0.75 s
    "starburst": star(size=1640, centre=(0.52, 0.71)),      # the same star from low in the picture
}


def lengths(shots: list[dict]) -> list[float]:
    """Seconds each shot fills: the part kept, plus any hold on its last frame (tail)."""
    return [round(s["end"] - s["start"] + s.get("tail", 0), 3) for s in shots]


def offsets(durations: list[float], fades: list[float]) -> list[float]:
    """Where each transition starts on the finished timeline."""
    out, t = [], 0.0
    for d, f in zip(durations, fades):
        t += d - f
        out.append(round(t, 3))
    return out


def total(durations: list[float], fades: list[float]) -> float:
    return round(sum(durations) - sum(fades), 3)


def enter(shot: dict) -> str:
    """The transition into a shot: a name of ours, any ffmpeg transition, or a plain dissolve."""
    kind = shot.get("enter", "fade")
    return NAMED.get(kind, kind)


def seen(i: int, shot: dict) -> str:
    """The picture of one shot, brought to one format."""
    return f"[{i}:v]scale={WIDTH}:{HEIGHT},fps={FPS},setsar=1,format=yuv420p,tpad=stop_mode=clone:stop_duration={shot.get('tail', 0)},settb=AVTB[v{i}]"


def heard(i: int, shot: dict, seconds: float) -> str:
    """The sound of one shot, cut to length and levelled."""
    return (f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={shot.get('gain', 0)}dB,"
            f"apad=whole_dur={seconds:.3f},atrim=0:{seconds:.3f},asetpts=PTS-STARTPTS[a{i}]")


def pictures(shots: list[dict], fades: list[float]) -> tuple[list[str], str]:
    """All pictures joined by their transitions: the filters, and the name of the stream that comes out."""
    parts, name = [seen(i, s) for i, s in enumerate(shots)], "v0"
    for i, (at, f) in enumerate(zip(offsets(lengths(shots), fades), fades), 1):
        parts.append(f"[{name}][v{i}]xfade=transition={enter(shots[i])}:duration={f}:offset={at}[vx{i}]")
        name = f"vx{i}"
    return parts, name


def sounds(shots: list[dict], fades: list[float]) -> tuple[list[str], str]:
    """All sounds joined by crossfades that last as long as the picture's transitions."""
    parts, name = [heard(i, s, d) for i, (s, d) in enumerate(zip(shots, lengths(shots)))], "a0"
    for i, f in enumerate(fades, 1):
        parts.append(f"[{name}][a{i}]acrossfade=d={f}:c1=qsin:c2=qsin[ax{i}]")
        name = f"ax{i}"
    return parts, name


def ending(stream: str, seconds: float, fade: float, opening: float = 0) -> str:
    """Let the first picture rise out of black (if asked) and the last one sink softly back into it."""
    rise = f"fade=t=in:st=0:d={opening}," if opening else ""
    return f"[{stream}]{rise}fade=t=out:st={round(seconds - fade, 3)}:d={fade}[vend]"


def spoken_over(stream: str, first: int, voices: list[dict], seconds: float, fade: float) -> str:
    """Lay separately recorded sentences over the joined sound, each at its own second of the film, and let the end die away."""
    parts = [f"[{first + i}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={v['gain']}dB,afade=t=in:d=0.03,"
             f"afade=t=out:st={round(v['end'] - v['start'] - 0.06, 3)}:d=0.06,adelay={round(v['at'] * 1000)}:all=1[o{i}]"
             for i, v in enumerate(voices)]
    names = "".join(f"[o{i}]" for i in range(len(voices)))
    return ";".join([*parts, f"[{stream}]{names}amix=inputs={len(voices) + 1}:normalize=0:duration=first,"
                     f"afade=t=out:st={round(seconds - fade, 3)}:d={fade}[aend]"])


def cut_inputs(pieces: list[dict]) -> list[str]:
    return [x for p in pieces for x in ("-ss", str(p["start"]), "-t", str(round(p["end"] - p["start"], 3)), "-i", p["file"])]


def command(shots: list[dict], fades: list[float], voices: list[dict], out: str, fade_out: float = 0.8, opening: float = 0, black: bool = False) -> list[str]:
    """The whole film without music. With black=True only the sound is made and the picture stays black, which takes seconds."""
    seconds = total(lengths(shots), fades)
    parts, a = sounds(shots, fades)
    if black:
        parts.append(f"color=black:s={WIDTH}x{HEIGHT}:r={FPS}:d={seconds}[vend]")
    else:
        more, v = pictures(shots, fades)
        parts += [*more, ending(v, seconds, fade_out, opening)]
    parts.append(spoken_over(a, len(shots), voices, seconds, fade_out))
    return [program("ffmpeg"), "-v", "error", "-y", *cut_inputs(shots), *cut_inputs(voices), "-filter_complex", ";".join(parts), "-map", "[vend]", "-map", "[aend]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-c:a", "aac", "-b:a", "256k", out]
