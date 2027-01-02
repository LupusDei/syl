"""The last step: the music goes under the voice and steps back whenever she speaks, everything is brought to one loudness, and the film is packed small.

It is the recipe of `assemble` and `share_copy` in explainer.py of the runwayml repository, for one clip that already holds all scenes.

python3 ../kit/mix.py out/film.mp4      prints the file to send to the user: the film, or a lighter copy if it is larger than 29 MB"""
from __future__ import annotations

import os
import sys

import tools
from tools import FPS

LOUDNESS, TRUE_PEAK = -16.0, -1.5
BED = "volume=0.22"                                                                     # how far the music lies under everything else
DUCK = "sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350"                 # and how it steps back while something is heard
SIZE = "834:1112"                                                                       # upright, for a phone or tablet in a child's hands
# loudnorm hands its sound on with 192,000 samples a second; "-ar 48000" makes it what every phone and television expects
LIMIT = 29 * 1024 * 1024                                                                # larger files cannot be sent to a phone from a session


def command(joined: str, music: str, out: str) -> list[str]:
    seconds = tools.duration(joined)
    graph = ";".join([
        f"[0:v]scale={SIZE},fps={FPS},setsar=1,format=yuv420p[v]",
        f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,apad=whole_dur={seconds:.3f},atrim=0:{seconds:.3f},asplit=2[said][key]",
        f"[1:a]atrim=0:{seconds:.3f},asetpts=PTS-STARTPTS,aformat=sample_rates=48000:channel_layouts=stereo,{BED},afade=t=in:d=1.5,afade=t=out:st={seconds - 2.5:.3f}:d=2.5[bed]",
        f"[bed][key]{DUCK}[ducked]",
        f"[said][ducked]amix=inputs=2:normalize=0:duration=first,loudnorm=I={LOUDNESS:g}:TP={TRUE_PEAK}:LRA=11[a]"])
    return [tools.program("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", joined, "-stream_loop", "-1", "-i", music, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", f"{seconds:.3f}", "-movflags", "+faststart", out]


def light_copy(film: str, limit: int = LIMIT) -> str:
    """The file to send: the film itself if it is small enough, else the best copy that is."""
    if os.path.getsize(film) <= limit:
        return film
    small = film.replace(".mp4", "-share.mp4")
    for quality in ("26", "28", "30", "32"):
        tools.run([tools.program("ffmpeg"), "-v", "error", "-y", "-i", film, "-c:v", "libx264", "-crf", quality, "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", small])
        if os.path.getsize(small) <= limit:
            return small
    raise SystemExit(f"{small} is still larger than {limit} bytes")


if __name__ == "__main__":
    print(light_copy(sys.argv[1]))
