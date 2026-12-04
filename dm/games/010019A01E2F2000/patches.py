# Metroid Prime 4: Beyond (010019A01E2F2000): main patches, keyed by NSO build ID.
#
# GPU frame-timer free pool underflow guard (v0 main+0x112018, v131072 main+0x1159f8):
# Graphics Thread maintains a fixed 3-slot NVN GPU frame-timer pool in a timer manager
# object (slot count at [x19+0x48], 16-byte shared-pointer slots at [x19+0x50..0x7f]).
# At frame start, the engine polls nvnSyncWait(cmd_fence, 0) once before blocking on
# frame_sync and never re-polls afterward. When host stalls (large 3D sparse creates or
# swapchain recreation) leave all 3 fences unsignaled at that early poll, none of the 3
# slots are recycled back to the free pool. The timer begin function then pops
# free_pool[free_pool_count - 1] with no count > 0 check, indexing [x19+0x40] (slot -1),
# writing &g_empty_refctrl over [x19+0x48] (turning free_pool_count into a large address),
# and crashing with SIGSEGV at main+0x115a2c / main+0x115a34 (v131072).
#
# Both builds end the pop sequence with two 4-byte alignment NOPs right before the main
# loop. Shifting the 4 pop instructions down by 8 bytes into those NOPs makes room for:
#   cmp w8, #0
#   b.le +0x130   ; jump directly to the function epilogue (v0: 0x11214c, v131072: 0x115b2c)
# When the pool is empty, the function returns cleanly without starting a GPU timer sample
# for that frame; when slots are available (w8 > 0), execution is identical.
CUTS = {
    # v0 1.0.0 main (SDK 19.3.13)
    'e860cbed57b09346c2cb2130c483bb13': [
        (0x112018,
         '694201912a11088b48017fa95f513fa91f2003d51f2003d5',
         '1f0100718d090054694201912a11088b48017fa95f513fa9',
         'GPU frame-timer begin: return early if free_pool_count <= 0 before popping free_pool[count-1]'),
    ],
    # v131072 1.1.0 main (SDK 19.3.15)
    '8275fbe1ec5191c279f3a943ad8524f4': [
        (0x1159f8,
         '694201912a11088b48017fa95f513fa91f2003d51f2003d5',
         '1f0100718d090054694201912a11088b48017fa95f513fa9',
         'GPU frame-timer begin: return early if free_pool_count <= 0 before popping free_pool[count-1]'),
    ],
}

BINDING = [
    {
        'what': 'GPU frame-timer begin: guard 3-slot free pool underflow when host stalls delay fence recycling',
        'now': 'build',
        'goal': 'game',
        'purpose': 'race',
        'checked': 'v0 (e860cbed57b09346c2cb2130c483bb13) and v131072 (8275fbe1ec5191c279f3a943ad8524f4) main disassembly and Android NSO rewrite, 2026-12-04',
        'why': 'the timer manager pops free_pool[--count] without checking count > 0 when an early non-blocking nvnSyncWait(0) poll misses fence completion during host stalls; a function fingerprint (MATCH_CUTS) could carry the guard across future updates',
        'blocked': 'only v0 and v131072 exist and host stall/sync reduction remains open',
    },
]
