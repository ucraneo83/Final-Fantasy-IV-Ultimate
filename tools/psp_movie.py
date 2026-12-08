"""Demux a PSP movie (PSMF .pmf) into streams ffmpeg can decode.

PSMF: a 2048-byte "PSMF" header (u32 BE at +8 = offset of the stream, u32 BE
at +12 = its size), then an MPEG program stream:
  * video: PES 0xE0, H.264 (480x272, 29.97 fps)
  * audio: private stream 1 (PES 0xBD), substream 0x00, 4-byte prefix, then
    ATRAC3plus frames, each with an 8-byte header "0F D0 pp pp 00 00 00 00"
    (pppp = codec parameters: frame size ((pppp & 0x3FF) * 8 + 8), channels
    ((pppp >> 10) & 7), sample rate index ((pppp >> 13) & 7)).
ffmpeg's own mpeg demuxer drops video packets in some of these files (Cid,
Crash), so both streams are taken out here: video as a raw H.264 stream,
audio as an OMA file (ffmpeg reads ATRAC3plus from OMA).

The movies are the user's (vanilla_psp/); the output is copyrighted data and
goes under build/ (untracked).

Usage: python3 -I psp_movie.py <movie.pmf> <out_base>
  -> <out_base>.h264 and <out_base>.oma (no .oma for a movie without audio)
"""
import sys

OMA_HEADER_SIZE = 0x60
OMA_ATRAC3P = 1


def packets(d):
    """Yield (stream id, payload) for each PES packet of a PSMF file."""
    i = int.from_bytes(d[8:12], "big")
    end = i + int.from_bytes(d[12:16], "big")
    while i < end - 6:
        if d[i:i + 3] != b"\0\0\1":
            i += 1
            continue
        sid = d[i + 3]
        if sid == 0xBA:                         # pack header
            i += 14 + (d[i + 13] & 7)
            continue
        length = int.from_bytes(d[i + 4:i + 6], "big")
        if sid in (0xE0, 0xBD):
            h = d[i + 8]
            yield sid, d[i + 9 + h:i + 6 + length]
        i += 6 + length


def demux(d):
    video, audio = bytearray(), bytearray()
    for sid, p in packets(d):
        if sid == 0xE0:
            video += p
        elif p[:1] == b"\0":
            audio += p[4:]
    frames, params, j = bytearray(), None, 0
    while j + 8 <= len(audio):
        assert audio[j:j + 2] == b"\x0f\xd0", f"atrac3plus desync at {j}"
        prm = audio[j + 2] << 8 | audio[j + 3]
        params = params or prm
        size = (prm & 0x3FF) * 8 + 8
        frames += audio[j + 8:j + 8 + size]
        j += 8 + size
    if params is None:                          # no audio (END.pmf)
        return bytes(video), None
    oma = bytearray(OMA_HEADER_SIZE)
    oma[0:6] = b"EA3\x01\x00" + bytes([OMA_HEADER_SIZE])
    oma[6:8] = b"\xff\xff"                     # not encrypted
    oma[32:36] = bytes([OMA_ATRAC3P, 0, params >> 8, params & 0xFF])
    return bytes(video), bytes(oma + frames)


def main():
    d = open(sys.argv[1], "rb").read()
    assert d[:4] == b"PSMF", "not a PSMF movie"
    video, oma = demux(d)
    open(sys.argv[2] + ".h264", "wb").write(video)
    if oma:
        open(sys.argv[2] + ".oma", "wb").write(oma)


if __name__ == "__main__":
    main()
