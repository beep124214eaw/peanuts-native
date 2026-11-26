"""PEANUTS(upstream-candidate): Retro Studios RFRM / SNVN reader extensions for Metroid Prime 4: Beyond
(010019A01E2F2000): 60-byte ADIR entries in PACK archives, zstd-wrapped MTRL payloads, zstd SNVN program
records with 4-byte-aligned nctl, and 8-byte inter-stage control alignment after SDK 19+ GLSLC extra tail
data (0x88c / 0x94c), while keeping existing DKCTF (big-endian 36-byte ADIR, zlib) and MPR (little-endian
52-byte ADIR, zlib) layouts working. Synthetic containers only; no game files needed."""
import os
import struct
import sys
import unittest
import zlib
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'dm/gfx/tools'))
_had = os.environ.get('DM_GAME')
os.environ['DM_GAME'] = '010012101468C000'   # any existing profile; the containers below are synthetic
import shader_split as ss
if _had is None:
    del os.environ['DM_GAME']
else:
    os.environ['DM_GAME'] = _had

try: from compression import zstd
except ImportError:
    try: from backports import zstd   # pyright: ignore[reportMissingImports]
    except ImportError: zstd = None

SPH_VS = 1 << 10   # SPH word 0 shader type 1 = vertex
SPH_PS = 5 << 10   # SPH word 0 shader type 5 = pixel


def make_stage(sph, code_len=0x100, extra_len=0, tag=1):
    """Build a synthetic NVN graphics (ctl, code) pair with optional GLSLC extra tail at +0x7e8/+0x7ec."""
    code = bytearray(code_len)
    code[:4] = ss.GFX_MAGIC
    struct.pack_into('<II', code, 0x30, sph, tag)
    ctl = bytearray(0x880 + extra_len)
    ctl[:4] = ss.CTL_MAGIC
    struct.pack_into('<I', ctl, 0x20, 0x880)
    struct.pack_into('<I', ctl, 0x704, code_len)
    if extra_len:
        struct.pack_into('<II', ctl, 0x7e8, 0x880, extra_len)
        ctl[0x880:0x880 + extra_len] = bytes([0xaa] * extra_len)
    return bytes(ctl), bytes(code)


def make_rfrm_chunk(fourcc, data, order='<'):
    return fourcc + struct.pack(order + 'QIII', len(data), 0, 0, 0) + data


def make_rfrm_form(form_type, body, order='<'):
    return b'RFRM' + struct.pack(order + 'QQ', len(body), 0) + form_type + struct.pack(order + 'II', 0, 0) + body


def make_snvn_record(stages, compress, order='<'):
    """Encode a program record: 13-byte header + compressed (codes + 8-byte-inter-stage-aligned ctls)."""
    codes = b''.join(code for _, code in stages)
    ctls = bytearray()
    for idx, (ctl, _) in enumerate(stages):
        ctls += ctl
        if idx + 1 < len(stages) and len(ctls) & 7:
            ctls += bytes(8 - (len(ctls) & 7))
    payload = codes + bytes(ctls)
    comp = compress(payload)
    hdr = struct.pack(order + 'IIBI', len(codes), len(ctls), 0, len(comp))
    return hdr + comp


def make_pack(adir_entry_size, mtrl_form, order='<'):
    """Build a minimal RFRM PACK with one MTRL entry of 36, 52, or 60 bytes."""
    guid = bytes(range(1, 17))
    # Header: 0x20 (PACK form) + 0x18 (ADIR chunk) + 4 (count) + adir_entry_size
    data_off = 0x20 + 0x18 + 4 + adir_entry_size
    ln = len(mtrl_form)
    if adir_entry_size == 36:
        entry = b'MTRL' + guid + struct.pack(order + 'QQ', data_off, ln)
    elif adir_entry_size == 52:
        entry = b'MTRL' + guid + struct.pack(order + 'IIQQQ', 0xdb, 0xdb, data_off, ln, ln)
    elif adir_entry_size == 60:
        entry = b'MTRL' + guid + struct.pack(order + 'IIQQQQ', 0xdb, 0xdb, data_off, ln, ln, 0)
    else:
        raise ValueError(adir_entry_size)
    adir = make_rfrm_chunk(b'ADIR', struct.pack(order + 'I', 1) + entry, order)
    return make_rfrm_form(b'PACK', adir + mtrl_form, order)


class RetroRfrmMp4Tests(unittest.TestCase):
    @unittest.skipIf(zstd is None, 'no zstd module (Python 3.14+ compression.zstd or backports.zstd)')
    def test_zstd_snvn_interstage_alignment_and_unpadded_final_stage(self):
        # Program 1: first stage has 0xc extra tail (0x88c -> 4-byte zero pad before stage 2)
        vs1, vcode1 = make_stage(SPH_VS, 0x200, extra_len=0xc, tag=1)
        ps1, pcode1 = make_stage(SPH_PS, 0x300, extra_len=0, tag=2)
        rec1 = make_snvn_record([(vs1, vcode1), (ps1, pcode1)], zstd.compress, '<')
        # Program 2: final stage ends on 0x88c with NO trailing pad (nctl = 0x110c, not % 0x40)
        vs2, vcode2 = make_stage(SPH_VS, 0x100, extra_len=0, tag=3)
        ps2, pcode2 = make_stage(SPH_PS, 0x400, extra_len=0xc, tag=4)
        rec2 = make_snvn_record([(vs2, vcode2), (ps2, pcode2)], zstd.compress, '<')
        # Also include a Switch 2 NVN2 sibling chunk that must be ignored by snvn_shaders
        snvn = make_rfrm_chunk(b'SNVN', b'\x00' * 16 + rec1 + b'\x00' * 44 + rec2, '<')
        nvn2 = make_rfrm_chunk(b'NVN2', b'ignored-switch2-payload', '<')
        arc = make_rfrm_form(b'MTRL', nvn2 + snvn, '<')

        out = ss.rfrm_shaders(arc, '/MaterialArchive.arc')
        self.assertEqual([st for _, st, _, _ in out], ['vs', 'ps', 'vs', 'ps'])
        self.assertEqual([len(ctl) for _, _, ctl, _ in out], [0x88c, 0x880, 0x880, 0x88c])
        self.assertEqual([len(code) for _, _, _, code in out], [0x200, 0x300, 0x100, 0x400])

    @unittest.skipIf(zstd is None, 'no zstd module (Python 3.14+ compression.zstd or backports.zstd)')
    def test_pack_60_byte_adir_and_zstd_mtrl(self):
        vs, vcode = make_stage(SPH_VS, 0x200, extra_len=0xcc, tag=10)   # 0x94c -> 4-byte pad to 0x950
        ps, pcode = make_stage(SPH_PS, 0x100, extra_len=0x18, tag=11)   # 0x898 -> 8-byte aligned
        rec = make_snvn_record([(vs, vcode), (ps, pcode)], zstd.compress, '<')
        inner = make_rfrm_chunk(b'EXPT', b'\x00' * 16, '<') + make_rfrm_chunk(b'SNVN', b'\x00' * 16 + rec, '<')
        mtrl_form = make_rfrm_form(b'MTRL', zstd.compress(inner), '<')
        pack = make_pack(60, mtrl_form, '<')

        out = ss.rfrm_shaders(pack, '/Patch/Z_198_NXPatch.pak.patch')
        self.assertEqual([st for _, st, _, _ in out], ['vs', 'ps'])
        self.assertEqual([len(ctl) for _, _, ctl, _ in out], [0x94c, 0x898])
        self.assertTrue(all(w.startswith('/Patch/Z_198_NXPatch.pak.patch/') for w, _, _, _ in out))

    def test_legacy_36_and_52_byte_zlib_packs_still_work(self):
        vs, vcode = make_stage(SPH_VS, 0x100, extra_len=0, tag=20)
        ps, pcode = make_stage(SPH_PS, 0x200, extra_len=0, tag=21)
        for entry_sz, order in ((36, '>'), (52, '<')):
            rec = make_snvn_record([(vs, vcode), (ps, pcode)], zlib.compress, order)
            inner = make_rfrm_form(b'MTRL', make_rfrm_chunk(b'SNVN', b'\x00' * 16 + rec, order), order)
            mtrl_form = make_rfrm_form(b'MTRL', zlib.compress(inner), order)
            pack = make_pack(entry_sz, mtrl_form, order)
            out = ss.rfrm_shaders(pack, f'/legacy_{entry_sz}.pak')
            self.assertEqual([st for _, st, _, _ in out], ['vs', 'ps'])

    def test_spurious_zstd_magic_in_zlib_snvn_does_not_require_zstd(self):
        vs, vcode = make_stage(SPH_VS, 0x100, extra_len=0, tag=30)
        ps, pcode = make_stage(SPH_PS, 0x200, extra_len=0, tag=31)
        rec = make_snvn_record([(vs, vcode), (ps, pcode)], zlib.compress, '<')
        # Stray ZSTD_MAGIC in header/table padding before a zlib record must not call zstd_mod()
        snvn = make_rfrm_chunk(b'SNVN', b'\x00' * 16 + ss.ZSTD_MAGIC + b'\x00' * 16 + rec, '<')
        arc = make_rfrm_form(b'MTRL', snvn, '<')
        with mock.patch.object(ss, 'zstd_mod', side_effect=AssertionError('zstd_mod should not be called')):
            out = ss.rfrm_shaders(arc, '/legacy_spurious.arc')
        self.assertEqual([st for _, st, _, _ in out], ['vs', 'ps'])


if __name__ == '__main__':
    unittest.main()
